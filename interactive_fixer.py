import os
import json
import shutil
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
from langchain_core.prompts import PromptTemplate
from config import Config


class PatchApplier:
    @staticmethod
    def create_backup(file_path: str) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"{file_path}.bak.{timestamp}"
        shutil.copy2(file_path, backup_path)
        return backup_path
    
    @staticmethod
    def extract_function_code(file_path: str, start_line: int, end_line: int) -> Optional[str]:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            start_idx = max(0, start_line - 1)
            end_idx = min(len(lines), end_line)
            function_lines = lines[start_idx:end_idx]
            
            return ''.join(function_lines)
        except Exception as e:
            print(f"  读取代码失败: {e}")
            return None
    
    @staticmethod
    def apply_patch(file_path: str, start_line: int, end_line: int, fixed_code: str) -> bool:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            start_idx = max(0, start_line - 1)
            end_idx = min(len(lines), end_line)
            
            if not fixed_code.endswith('\n'):
                fixed_code += '\n'
            
            fixed_lines = fixed_code.splitlines(True)
            
            new_lines = lines[:start_idx] + fixed_lines + lines[end_idx:]
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.writelines(new_lines)
            
            return True
        except Exception as e:
            print(f"  应用补丁失败: {e}")
            return False


class FixPrompt:
    FIX_CODE = PromptTemplate(
        input_variables=["code", "file_type", "function_name", "bug_description", "suggestion"],
        template="""你是一位专业的代码修复专家。请修复以下{file_type}代码中的Bug。

函数名称: {function_name}

原始代码:
```
{code}
```

Bug描述: {bug_description}

修复建议: {suggestion}

请只返回修复后的完整函数代码，不要添加任何解释或markdown标记。确保代码可以直接替换原函数。"""
    )


class InteractiveFixer:
    def __init__(self, llm_client, report: Dict[str, Any]):
        self.llm_client = llm_client
        self.report = report
        self.all_bugs = []
        self.patch_applier = PatchApplier()
        self._collect_all_bugs()
    
    def _collect_all_bugs(self):
        bugs = self.report.get("all_issues", {}).get("potential_bugs", [])
        
        indexed_bugs = []
        for i, bug in enumerate(bugs, 1):
            indexed_bugs.append({
                "index": i,
                **bug
            })
        
        self.all_bugs = indexed_bugs
    
    def start(self):
        if not self.all_bugs:
            print("\n✅ 没有发现需要修复的Bug!")
            return
        
        print("\n" + "=" * 70)
        print("🔧 交互式修复模式")
        print("=" * 70)
        
        while True:
            self._show_bug_list()
            
            if not self.all_bugs:
                print("\n✅ 所有Bug已处理完毕!")
                break
            
            choice = input("\n请输入要修复的Bug编号 (输入 'q' 退出): ").strip()
            
            if choice.lower() == 'q':
                print("\n👋 退出修复模式")
                break
            
            try:
                bug_idx = int(choice) - 1
                if 0 <= bug_idx < len(self.all_bugs):
                    self._fix_bug(self.all_bugs[bug_idx])
                else:
                    print(f"❌ 无效的编号，请输入 1-{len(self.all_bugs)} 之间的数字")
            except ValueError:
                print("❌ 请输入有效的数字编号")
    
    def _show_bug_list(self):
        print(f"\n📋 发现 {len(self.all_bugs)} 个潜在Bug:")
        print("-" * 70)
        
        for bug in self.all_bugs:
            severity_color = {
                "high": "🔴",
                "medium": "🟡",
                "low": "🟢"
            }.get(bug.get("severity", "low"), "⚪")
            
            print(f"\n[{bug['index']}] {severity_color} [{bug.get('severity', 'unknown').upper()}]")
            print(f"    文件: {bug.get('source_file', 'unknown')}")
            print(f"    位置: {bug.get('element_name', 'unknown')}")
            print(f"    描述: {bug.get('description', 'N/A')}")
            print(f"    建议: {bug.get('suggestion', 'N/A')}")
        
        print("-" * 70)
    
    def _fix_bug(self, bug: Dict[str, Any]):
        print(f"\n" + "=" * 70)
        print(f"🔨 开始修复 Bug #{bug['index']}")
        print("=" * 70)
        
        file_path = self._find_file_path(bug)
        if not file_path:
            print("❌ 找不到文件路径")
            return
        
        element_name = bug.get("element_name", "")
        element_info = self._find_element_info(file_path, element_name)
        
        if not element_info:
            print("❌ 找不到函数/类位置信息")
            return
        
        start_line = element_info["start_line"]
        end_line = element_info["end_line"]
        file_type = element_info["file_type"]
        
        print(f"\n📄 文件: {file_path}")
        print(f"📍 位置: 第 {start_line} - {end_line} 行")
        
        original_code = PatchApplier.extract_function_code(file_path, start_line, end_line)
        if not original_code:
            print("❌ 无法读取原始代码")
            return
        
        print(f"\n📝 原始代码 ({len(original_code)} 字符):")
        print("-" * 50)
        print(original_code)
        print("-" * 50)
        
        confirm = input("\n是否继续生成修复代码? (Y/n): ").strip().lower()
        if confirm == 'n':
            print("⏭️  跳过此Bug")
            return
        
        print("\n🤖 正在生成修复代码...")
        fixed_code = self._generate_fix(
            original_code, 
            file_type, 
            element_name,
            bug.get("description", ""),
            bug.get("suggestion", "")
        )
        
        if not fixed_code:
            print("❌ 生成修复代码失败")
            return
        
        print(f"\n✅ 生成的修复代码:")
        print("-" * 50)
        print(fixed_code)
        print("-" * 50)
        
        apply_confirm = input("\n是否应用此修复? 此操作将自动备份原文件 (Y/n): ").strip().lower()
        if apply_confirm == 'n':
            print("⏭️  跳过应用修复")
            return
        
        print("\n💾 创建备份...")
        backup_path = PatchApplier.create_backup(file_path)
        print(f"   备份文件: {backup_path}")
        
        print("📝 应用补丁...")
        success = PatchApplier.apply_patch(file_path, start_line, end_line, fixed_code)
        
        if success:
            print("✅ 修复成功应用!")
            self._remove_fixed_bug(bug["index"])
        else:
            print("❌ 修复应用失败")
    
    def _find_file_path(self, bug: Dict[str, Any]) -> Optional[str]:
        relative_path = bug.get("source_file", "")
        
        for file_info in self.report.get("files", []):
            if file_info.get("relative_path") == relative_path:
                return file_info.get("file_path")
        
        return None
    
    def _find_element_info(self, file_path: str, element_name: str) -> Optional[Dict[str, Any]]:
        for file_info in self.report.get("files", []):
            if file_info.get("file_path") == file_path:
                for elem in file_info.get("elements", []):
                    if elem.get("name") == element_name:
                        return {
                            "start_line": elem.get("start_line", 0),
                            "end_line": elem.get("end_line", 0),
                            "file_type": file_info.get("file_type", "py")
                        }
        return None
    
    def _generate_fix(self, code: str, file_type: str, function_name: str,
                     bug_description: str, suggestion: str) -> Optional[str]:
        try:
            prompt = FixPrompt.FIX_CODE.format(
                code=code[:Config.MAX_CODE_LENGTH],
                file_type=file_type,
                function_name=function_name,
                bug_description=bug_description,
                suggestion=suggestion
            )
            
            response = self.llm_client.llm.invoke(prompt)
            response = response.strip()
            
            if response.startswith("```"):
                lines = response.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                response = '\n'.join(lines)
            
            response = response.strip()
            return response if response else None
            
        except Exception as e:
            print(f"  生成修复代码时出错: {e}")
            return None
    
    def _remove_fixed_bug(self, index: int):
        self.all_bugs = [b for b in self.all_bugs if b["index"] != index]
        
        for i, bug in enumerate(self.all_bugs, 1):
            bug["index"] = i


def load_latest_report(report_dir: str = None) -> Optional[Dict[str, Any]]:
    report_dir = report_dir or Config.REPORT_DIR
    report_path = Path(report_dir)
    
    if not report_path.exists():
        return None
    
    reports = list(report_path.glob("code_quality_report_*.json"))
    if not reports:
        return None
    
    latest_report = max(reports, key=lambda x: x.stat().st_mtime)
    
    with open(latest_report, 'r', encoding='utf-8') as f:
        return json.load(f)
