#!/usr/bin/env python3
"""测试AST代码扫描器"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from code_scanner import CodeScanner


def test_ast_scanner():
    print("=" * 60)
    print("测试AST代码扫描器")
    print("=" * 60)
    
    test_dir = Path(__file__).parent / "test_examples"
    
    scanner = CodeScanner(str(test_dir))
    results = scanner.scan()
    
    print(f"\n扫描到 {len(results)} 个文件:")
    for file_info in results:
        print(f"\n📄 {file_info['file_name']} ({file_info['total_lines']} 行)")
        print(f"   提取到 {len(file_info['elements'])} 个代码元素:")
        
        for elem in file_info['elements']:
            code_len = len(elem['code'])
            print(f"   - [{elem['type']}] {elem['name']}")
            print(f"     行号: {elem['start_line']}-{elem['end_line']}")
            print(f"     代码长度: {code_len} 字符")
            if code_len > 2000:
                print(f"     ⚠️  代码已被截断!")
    
    print("\n" + "=" * 60)
    print("测试通过!")
    print("=" * 60)


def create_large_test_file():
    """创建一个大的测试文件，用于测试代码截断功能"""
    test_dir = Path(__file__).parent / "test_examples"
    test_dir.mkdir(exist_ok=True)
    
    large_file = test_dir / "large_function.py"
    
    code_lines = [
        "def very_large_function():",
        '    """这是一个很大的函数，用于测试代码截断功能"""',
        "    result = []",
    ]
    
    for i in range(200):
        code_lines.append(f"    # 这是第 {i} 行代码，用于增加函数长度")
        code_lines.append(f"    item_{i} = {i} * 2 + {i} % 3")
        code_lines.append(f"    result.append(item_{i})")
    
    code_lines.extend([
        "    for i in range(len(result)):",
        "        if result[i] > 100:",
        "            result[i] = result[i] * 0.5",
        "        else:",
        "            result[i] = result[i] + 10",
        "    return result",
        "",
        "class LargeClass:",
        '    """大的类，用于测试"""',
        "    def __init__(self):",
        "        self.data = []",
        "",
        "    def process_data(self):",
        "        result = []",
    ])
    
    for i in range(100):
        code_lines.append(f"        # 处理数据步骤 {i}")
        code_lines.append(f"        step_{i} = lambda x: x + {i}")
        code_lines.append(f"        result.append(step_{i}({i}))")
    
    code_lines.extend([
        "        return result",
    ])
    
    with open(large_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(code_lines))
    
    print(f"已创建大测试文件: {large_file}")
    print(f"总行数: {len(code_lines)}")
    return large_file


if __name__ == "__main__":
    create_large_test_file()
    print()
    test_ast_scanner()
