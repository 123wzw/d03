import click
import sys
import json
from typing import List, Dict, Any
from pathlib import Path

from config import Config
from code_scanner import CodeScanner
from llm_client import LLMClient
from report_generator import ReportGenerator
from interactive_fixer import InteractiveFixer, load_latest_report


class CodeReviewer:
    def __init__(self, target_dir: str, model: str = None):
        self.target_dir = target_dir
        self.scanner = CodeScanner(target_dir)
        self.llm_client = LLMClient(model=model)
        self.report_generator = ReportGenerator()
    
    def check_llm_connection(self) -> bool:
        print("正在测试与本地LLM服务的连接...")
        if self.llm_client.check_connection():
            print("✓ LLM服务连接成功")
            return True
        else:
            print("✗ LLM服务连接失败，请确保Ollama正在运行")
            print(f"  当前配置的服务地址: {Config.OLLAMA_BASE_URL}")
            print(f"  当前配置的模型: {Config.LLM_MODEL}")
            return False
    
    def run_review(self, skip_connection_check: bool = False, no_interactive: bool = False) -> Dict[str, Any]:
        if not skip_connection_check and not self.check_llm_connection():
            raise ConnectionError("无法连接到LLM服务")
        
        print(f"\n开始扫描目录: {self.target_dir}")
        scan_results = self.scanner.scan()
        
        if not scan_results:
            print("未找到支持的代码文件")
            return {}
        
        total_files = len(scan_results)
        total_elements = sum(len(f["elements"]) for f in scan_results)
        print(f"✓ 扫描完成，发现 {total_files} 个文件，{total_elements} 个代码元素")
        
        print("\n开始代码审查...")
        analysis_results = self._analyze_all_elements(scan_results)
        
        print("\n正在生成报告...")
        report = self.report_generator.generate(scan_results, analysis_results)
        
        report_path = self.report_generator.save_report(report)
        print(f"✓ 报告已保存至: {report_path}")
        
        self.report_generator.print_summary(report)
        
        if not no_interactive:
            self._ask_interactive_fix(report)
        
        return report
    
    def _ask_interactive_fix(self, report: Dict[str, Any]):
        total_bugs = len(report.get("all_issues", {}).get("potential_bugs", []))
        
        if total_bugs == 0:
            print("\n✅ 没有发现需要修复的Bug，代码质量很好!")
            return
        
        print(f"\n📊 发现 {total_bugs} 个潜在Bug可以修复")
        
        while True:
            choice = input("\n是否进入交互式修复模式? (Y/n): ").strip().lower()
            if choice in ('', 'y', 'yes'):
                fixer = InteractiveFixer(self.llm_client, report)
                fixer.start()
                break
            elif choice in ('n', 'no'):
                print("\n👋 跳过交互式修复")
                break
            else:
                print("  请输入 'y' 或 'n'")
    
    def _analyze_all_elements(self, scan_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        analysis_results = []
        total_elements = sum(len(f["elements"]) for f in scan_results)
        current = 0
        
        for file_info in scan_results:
            file_path = file_info["file_path"]
            file_type = file_info["file_type"]
            relative_path = file_info["relative_path"]
            
            for element in file_info["elements"]:
                current += 1
                element_name = element["name"]
                element_type = element["type"]
                code = element["code"]
                
                print(f"  [{current}/{total_elements}] 正在分析 {relative_path}: {element_name} ({element_type})...", end="", flush=True)
                
                analysis = self.llm_client.analyze_code(code, file_type, element_name)
                
                if analysis:
                    print(f" ✓ 评分: {analysis['overall_score']}")
                else:
                    print(" ✗ 分析失败")
                
                analysis_results.append({
                    "file_path": file_path,
                    "relative_path": relative_path,
                    "element_name": element_name,
                    "element_type": element_type,
                    "analysis": analysis
                })
        
        return analysis_results


@click.group()
def cli():
    """本地代码质量分析工具"""
    pass


@cli.command()
@click.argument('target_dir', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--model', '-m', default=None, help='指定使用的LLM模型名称')
@click.option('--skip-check', is_flag=True, help='跳过LLM连接检查')
@click.option('--no-interactive', is_flag=True, help='禁用交互式修复模式')
def review(target_dir, model, skip_check, no_interactive):
    """
    执行代码质量审查
    
    TARGET_DIR: 要分析的目标目录路径
    """
    try:
        reviewer = CodeReviewer(target_dir, model=model)
        reviewer.run_review(skip_connection_check=skip_check, no_interactive=no_interactive)
    except Exception as e:
        print(f"\n错误: {e}")
        sys.exit(1)


@cli.command()
@click.argument('report_file', type=click.Path(exists=True, file_okay=True, dir_okay=False), required=False)
@click.option('--model', '-m', default=None, help='指定使用的LLM模型名称')
def fix(report_file, model):
    """
    交互式修复模式（基于最新的审查报告）
    
    REPORT_FILE: 可选，指定要使用的报告文件路径
    """
    try:
        llm_client = LLMClient(model=model)
        
        if report_file:
            print(f"📄 加载报告: {report_file}")
            with open(report_file, 'r', encoding='utf-8') as f:
                report = json.load(f)
        else:
            print("🔍 查找最新的审查报告...")
            report = load_latest_report()
            if not report:
                print("❌ 未找到审查报告，请先运行 'review' 命令")
                sys.exit(1)
            print(f"✓ 加载报告完成")
        
        fixer = InteractiveFixer(llm_client, report)
        fixer.start()
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    cli()
