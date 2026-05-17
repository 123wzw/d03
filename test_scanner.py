from code_scanner import CodeScanner

scanner = CodeScanner('test_examples')
results = scanner.scan()
print(f'扫描到 {len(results)} 个文件')
for f in results:
    print(f'  {f["file_name"]}: {len(f["elements"])} 个元素')
    for elem in f['elements']:
        print(f'    - {elem["type"]}: {elem["name"]} (第{elem["start_line"]}-{elem["end_line"]}行)')
print('扫描测试成功!')
