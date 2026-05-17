import ast
import re
from typing import List, Dict, Any, Optional
from pathlib import Path
from config import Config


class CodeElement:
    def __init__(self, name: str, element_type: str, code: str, start_line: int, end_line: int):
        self.name = name
        self.type = element_type
        self.code = code
        self.start_line = start_line
        self.end_line = end_line


class PythonASTVisitor(ast.NodeVisitor):
    def __init__(self, source_lines: List[str], max_code_length: int):
        self.source_lines = source_lines
        self.max_code_length = max_code_length
        self.elements: List[Dict[str, Any]] = []
    
    def visit_FunctionDef(self, node):
        self._extract_element(node, "function")
        self.generic_visit(node)
    
    def visit_AsyncFunctionDef(self, node):
        self._extract_element(node, "function")
        self.generic_visit(node)
    
    def visit_ClassDef(self, node):
        self._extract_element(node, "class")
        self.generic_visit(node)
    
    def _extract_element(self, node, element_type: str):
        start_line = node.lineno - 1
        end_line = node.end_lineno if hasattr(node, 'end_lineno') else start_line
        
        code_lines = self.source_lines[start_line:end_line]
        code = "\n".join(code_lines)
        
        if len(code) > self.max_code_length:
            code = self._truncate_code(code, self.max_code_length)
        
        self.elements.append({
            "name": node.name,
            "type": element_type,
            "code": code,
            "start_line": start_line + 1,
            "end_line": end_line
        })
    
    def _truncate_code(self, code: str, max_length: int) -> str:
        if len(code) <= max_length:
            return code
        
        lines = code.split("\n")
        result_lines = []
        current_length = 0
        
        for line in lines:
            if current_length + len(line) + 1 > max_length:
                result_lines.append("    # ... (代码过长，已截断 ...")
                break
            result_lines.append(line)
            current_length += len(line) + 1
        
        return "\n".join(result_lines)


class CodeScanner:
    def __init__(self, target_dir: str):
        self.target_dir = Path(target_dir)
        if not self.target_dir.exists():
            raise FileNotFoundError(f"目录不存在: {target_dir}")
        self.max_code_length = Config.MAX_CODE_LENGTH
    
    def scan(self) -> List[Dict[str, Any]]:
        all_files = []
        for ext in Config.SUPPORTED_EXTENSIONS:
            for file_path in self.target_dir.rglob(f"*{ext}"):
                if self._should_skip(file_path):
                    continue
                file_info = self._parse_file(file_path)
                if file_info:
                    all_files.append(file_info)
        return all_files
    
    def _should_skip(self, file_path: Path) -> bool:
        skip_patterns = [
            "__pycache__",
            "node_modules",
            ".git",
            ".venv",
            "venv",
            "env",
            ".env",
            "dist",
            "build",
            ".idea",
            ".vscode"
        ]
        for pattern in skip_patterns:
            if pattern in file_path.parts:
                return True
        return False
    
    def _parse_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                lines = content.split("\n")
        except UnicodeDecodeError:
            try:
                with open(file_path, "r", encoding="gbk") as f:
                    content = f.read()
                    lines = content.split("\n")
            except Exception as e:
                print(f"无法读取文件 {file_path}: {e}")
                return None
        
        file_type = file_path.suffix.lstrip(".")
        elements = []
        
        if file_type == "py":
            elements = self._parse_python_ast(content, lines)
        elif file_type == "js":
            elements = self._parse_javascript(content, lines)
        
        relative_path = file_path.relative_to(self.target_dir)
        
        return {
            "file_path": str(file_path),
            "relative_path": str(relative_path),
            "file_type": file_type,
            "file_name": file_path.name,
            "total_lines": len(lines),
            "elements": elements
        }
    
    def _parse_python_ast(self, content: str, lines: List[str]) -> List[Dict[str, Any]]:
        try:
            tree = ast.parse(content)
            visitor = PythonASTVisitor(lines, self.max_code_length)
            visitor.visit(tree)
            return visitor.elements
        except SyntaxError as e:
            print(f"  AST解析失败，回退到正则匹配: {e}")
            return self._parse_python_regex(content, lines)
        except Exception as e:
            print(f"  AST解析错误: {e}")
            return []
    
    def _parse_python_regex(self, content: str, lines: List[str]) -> List[Dict[str, Any]]:
        elements = []
        class_pattern = re.compile(r'^(\s*)class\s+(\w+)')
        func_pattern = re.compile(r'^(\s*)def\s+(\w+)')
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            class_match = class_pattern.match(line)
            if class_match:
                element = self._extract_python_block(lines, i, "class", class_match.group(2))
                if element:
                    elements.append(element)
                    i = element["end_line"] - 1
            
            func_match = func_pattern.match(line)
            if func_match and not class_match:
                element = self._extract_python_block(lines, i, "function", func_match.group(2))
                if element:
                    elements.append(element)
                    i = element["end_line"] - 1
            
            i += 1
        
        return elements
    
    def _extract_python_block(self, lines: List[str], start_idx: int, 
                            element_type: str, name: str) -> Optional[Dict[str, Any]]:
        base_indent = len(lines[start_idx]) - len(lines[start_idx].lstrip())
        
        end_idx = start_idx + 1
        while end_idx < len(lines):
            current_line = lines[end_idx]
            if current_line.strip():
                current_indent = len(current_line) - len(current_line.lstrip())
                if current_indent <= base_indent and not current_line.strip().startswith((')', ']', '}')):
                    break
            end_idx += 1
        
        code_lines = lines[start_idx:end_idx]
        code = "\n".join(code_lines)
        
        if len(code) > self.max_code_length:
            code = self._truncate_code(code, self.max_code_length)
        
        return {
            "name": name,
            "type": element_type,
            "code": code,
            "start_line": start_idx + 1,
            "end_line": end_idx
        }
    
    def _parse_javascript(self, content: str, lines: List[str]) -> List[Dict[str, Any]]:
        elements = []
        
        class_pattern = re.compile(r'^\s*class\s+(\w+)')
        func_patterns = [
            re.compile(r'^\s*(?:(?:async\s+)?function\s+(\w+)'),
            re.compile(r'^\s*(?:async\s+)?(\w+)\s*[:=]\s*(?:async\s+)?(?:function\s*)?\('),
            re.compile(r'^\s*(?:async\s+)?(\w+)\s*\([^)]*\)\s*\{'),
            re.compile(r'^\s*(?:async\s+)?const\s+(\w+)\s*=\s*(?:async\s+)?\(')
        ]
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            class_match = class_pattern.match(line)
            if class_match:
                element = self._extract_js_block(lines, i, "class", class_match.group(1))
                if element:
                    elements.append(element)
                    i = element["end_line"] - 1
                i += 1
                continue
            
            for pattern in func_patterns:
                func_match = pattern.match(line)
                if func_match:
                    func_name = func_match.group(1)
                    if func_name not in ['if', 'for', 'while', 'switch', 'catch', 'try']:
                        element = self._extract_js_block(lines, i, "function", func_name)
                        if element:
                            elements.append(element)
                            i = element["end_line"] - 1
                    break
            
            i += 1
        
        return elements
    
    def _extract_js_block(self, lines: List[str], start_idx: int,
                         element_type: str, name: str) -> Optional[Dict[str, Any]]:
        brace_count = 0
        found_brace = False
        end_idx = start_idx
        
        while end_idx < len(lines):
            line = lines[end_idx]
            for char in line:
                if char == '{':
                    brace_count += 1
                    found_brace = True
                elif char == '}':
                    brace_count -= 1
            
            if found_brace and brace_count == 0:
                break
            end_idx += 1
        
        end_idx = min(end_idx + 1, len(lines))
        
        code_lines = lines[start_idx:end_idx]
        code = "\n".join(code_lines)
        
        if len(code) > self.max_code_length:
            code = self._truncate_code(code, self.max_code_length)
        
        return {
            "name": name,
            "type": element_type,
            "code": code,
            "start_line": start_idx + 1,
            "end_line": end_idx
        }
    
    def _truncate_code(self, code: str, max_length: int) -> str:
        if len(code) <= max_length:
            return code
        
        lines = code.split("\n")
        result_lines = []
        current_length = 0
        truncate_msg = "    /* ... (代码过长，已截断) ... */"
        
        for i, line in enumerate(lines):
            if current_length + len(line) + len(truncate_msg) > max_length:
                result_lines.append(truncate_msg)
                break
            result_lines.append(line)
            current_length += len(line) + 1
        
        return "\n".join(result_lines)
