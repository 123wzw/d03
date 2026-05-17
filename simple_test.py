#!/usr/bin/env python3
"""简单测试脚本"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

print("测试1: 导入模块...")
try:
    from config import Config
    print("✓ Config 导入成功")
    print(f"  MAX_CODE_LENGTH = {Config.MAX_CODE_LENGTH}")
except Exception as e:
    print(f"✗ Config 导入失败: {e}")

print("\n测试2: 测试 code_scanner...")
try:
    from code_scanner import CodeScanner, PythonASTVisitor
    print("✓ CodeScanner 导入成功")
except Exception as e:
    print(f"✗ CodeScanner 导入失败: {e}")

print("\n测试3: 测试 llm_client...")
try:
    from llm_client import LLMClient, JSONRecovery
    print("✓ LLMClient 导入成功")
except Exception as e:
    print(f"✗ LLMClient 导入失败: {e}")

print("\n测试4: 测试 JSONRecovery 功能...")
try:
    recovery = JSONRecovery()
    
    test_json = '''```json
    {
      "potential_bugs": [],
      "performance_issues": [],
      "best_practices": [],
      "overall_score": 85,
      "summary": "test"
    }
    ```'''
    
    extracted = recovery.extract_json(test_json)
    print(f"✓ extract_json 工作正常: {len(extracted)} 字符")
    
    test_bad = '{ "a": 1, "b": 2, }'
    fixed = recovery.fix_trailing_commas(test_bad)
    print(f"✓ fix_trailing_commas 工作正常")
    print(f"  原: {test_bad}")
    print(f"  修复: {fixed}")
    
except Exception as e:
    print(f"✗ JSONRecovery 测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*50)
print("所有测试完成!")
print("="*50)
