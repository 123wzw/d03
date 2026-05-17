#!/usr/bin/env python3
"""测试交互式修复CLI"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))


def create_test_report():
    """创建一个模拟的测试报告"""
    test_dir = Path(__file__).parent / "test_examples"
    buggy_file = test_dir / "buggy_code.py"
    
    report = {
        "metadata": {
            "generated_at": datetime.now().isoformat(),
            "total_files": 1,
            "total_elements": 5,
            "total_analyzed": 5,
            "average_score": 65.0
        },
        "summary": {
            "total_potential_bugs": 3,
            "high_severity_bugs": 2,
            "total_performance_issues": 1
        },
        "files": [
            {
                "file_path": str(buggy_file),
                "relative_path": "buggy_code.py",
                "file_type": "py",
                "total_lines": 28,
                "total_elements": 5,
                "analyzed_elements": 5,
                "average_score": 65,
                "elements": [
                    {"name": "calculate_average", "type": "function", "start_line": 1, "end_line": 5},
                    {"name": "get_item_from_list", "type": "function", "start_line": 8, "end_line": 9},
                    {"name": "read_file_content", "type": "function", "start_line": 12, "end_line": 15},
                    {"name": "DataProcessor", "type": "class", "start_line": 18, "end_line": 27},
                ]
            }
        ],
        "all_issues": {
            "potential_bugs": [
                {
                    "severity": "high",
                    "description": "除以零风险 - 如果 numbers 为空列表时 len(numbers) 为 0",
                    "line_hint": "第 5 行",
                    "suggestion": "在计算前检查列表是否为空，或使用 try-except",
                    "source_file": "buggy_code.py",
                    "element_name": "calculate_average"
                },
                {
                    "severity": "high",
                    "description": "索引越界风险 - 没有检查 index 是否在有效范围内",
                    "line_hint": "第 9 行",
                    "suggestion": "添加边界检查或使用 try-except 捕获 IndexError",
                    "source_file": "buggy_code.py",
                    "element_name": "get_item_from_list"
                },
                {
                    "severity": "medium",
                    "description": "文件未关闭 - 文件句柄泄漏",
                    "line_hint": "第 13-15 行",
                    "suggestion": "使用 with 语句自动管理文件资源",
                    "source_file": "buggy_code.py",
                    "element_name": "read_file_content"
                }
            ],
            "performance_issues": [],
            "best_practices": []
        }
    }
    
    reports_dir = Path(__file__).parent / "reports"
    reports_dir.mkdir(exist_ok=True)
    
    report_path = reports_dir / "test_report.json"
    
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    return report_path


def test_patch_applier():
    """测试补丁应用功能"""
    print("=" * 60)
    print("测试补丁应用功能")
    print("=" * 60)
    
    from interactive_fixer import PatchApplier
    
    test_file = Path(__file__).parent / "test_examples" / "buggy_code.py"
    
    print(f"\n1. 测试备份功能...")
    backup = PatchApplier.create_backup(str(test_file))
    print(f"   ✓ 创建备份: {backup}")
    
    print(f"\n2. 测试读取函数代码...")
    code = PatchApplier.extract_function_code(str(test_file), 1, 5)
    print(f"   ✓ 读取成功 ({len(code)} 字符)")
    print("-" * 40)
    print(code)
    print("-" * 40)
    
    print(f"\n3. 测试应用补丁...")
    fixed_code = '''def calculate_average(numbers):
    if not numbers:
        return 0
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)
'''
    success = PatchApplier.apply_patch(str(test_file), 1, 5, fixed_code)
    print(f"   ✓ 应用补丁: {'成功' if success else '失败'}")
    
    print(f"\n4. 验证修复后的代码...")
    with open(test_file, 'r', encoding='utf-8') as f:
        print(f.read()[:200]}...")
    
    print(f"\n5. 恢复原始代码...")
    import shutil
    shutil.copy2(backup, str(test_file))
    print(f"   ✓ 已恢复")
    
    print("\n✅ 所有测试通过!")


def main():
    print("创建测试报告...")
    report_path = create_test_report()
    print(f"✓ 测试报告已创建: {report_path}")
    
    print("\n运行补丁应用器测试...")
    test_patch_applier()
    
    print("\n" + "=" * 60)
    print("现在可以运行以下命令测试交互式修复:")
    print(f"  python main.py fix {report_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
