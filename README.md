# 本地代码质量分析工具

一个基于本地LLM的代码质量自动化审查工具，支持Python和JavaScript代码。

## 功能特性

- 🔍 **文件扫描**: 递归扫描指定目录下的 .py 和 .js 文件
- 🧠 **本地LLM推理**: 对接 Ollama 或 LM Studio 本地运行的开源大模型
- 🐛 **Bug检测**: 自动识别代码中的潜在Bug
- ⚡ **性能优化**: 提供性能问题和优化建议
- 📊 **质量评分**: 为每个函数/类生成代码质量评分
- 📝 **JSON报告**: 生成详细的审查报告并保存为JSON格式

## 项目结构

```
.
├── config.py           # 配置文件
├── code_scanner.py     # 文件扫描器模块
├── llm_client.py       # LLM客户端模块
├── report_generator.py # 报告生成器模块
├── main.py             # 主程序入口
├── requirements.txt    # 依赖包列表
├── .env.example        # 环境变量示例
└── README.md           # 说明文档
```

## 安装步骤

### 1. 安装Python依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并根据需要修改配置：

```bash
cp .env.example .env
```

配置项说明：

```env
OLLAMA_BASE_URL=http://localhost:11434  # Ollama服务地址
LLM_MODEL=llama3                         # 使用的模型名称
LLM_TEMPERATURE=0.1                      # 温度参数
LLM_TIMEOUT=120                          # 超时时间(秒)
MAX_CODE_LENGTH=4000                     # 最大代码长度
REPORT_DIR=./reports                     # 报告输出目录
```

### 3. 安装并启动Ollama

请参考 [Ollama官方文档](https://ollama.ai/) 安装并启动本地服务，然后拉取所需的模型：

```bash
ollama pull llama3
# 或使用其他模型如 qwen:
ollama pull qwen
```

## 使用方法

### 基本使用

```bash
python main.py /path/to/your/code/directory
```

### 指定模型

```bash
python main.py /path/to/your/code/directory --model qwen
```

### 跳过连接检查

```bash
python main.py /path/to/your/code/directory --skip-check
```

### 查看帮助

```bash
python main.py --help
```

## 报告说明

生成的JSON报告包含以下内容：

- **metadata**: 报告元数据（生成时间、文件数、元素数、平均评分等）
- **summary**: 问题摘要（Bug总数、高严重度Bug、性能问题总数等）
- **files**: 按文件分组的详细分析结果
  - 文件路径、类型、行数
  - 每个函数/类的分析结果
- **all_issues**: 所有问题的集合
  - potential_bugs: 潜在Bug列表
  - performance_issues: 性能问题列表
  - best_practices: 最佳实践建议

## 模块说明

### 1. CodeScanner (代码扫描器)

负责：
- 递归扫描目标目录
- 识别 .py 和 .js 文件
- 提取文件中的类和函数结构
- 记录代码位置和内容

### 2. LLMClient (LLM客户端)

负责：
- 对接本地 Ollama 服务
- 构造代码审查Prompt
- 解析LLM返回的JSON结果
- 结果验证和容错处理

### 3. ReportGenerator (报告生成器)

负责：
- 汇总分析结果
- 计算统计数据
- 生成结构化报告
- 输出到JSON文件
- 打印摘要信息

## 支持的模型

理论上支持所有通过Ollama运行的模型，推荐使用：

- **llama3**: Meta的Llama 3模型
- **qwen**: 通义千问
- **mistral**: Mistral模型
- **codellama**: CodeLlama代码专用模型

## 注意事项

1. 确保本地Ollama服务正在运行
2. 首次运行需要先拉取模型
3. 大代码库分析可能需要较长时间
4. LLM的分析结果仅供参考，建议人工复核

## 故障排除

### 连接Ollama失败

检查：
- Ollama服务是否启动：`ollama serve`
- 服务地址是否正确
- 模型是否已拉取：`ollama list`

### 模型响应超时

修改 `.env` 文件中的 `LLM_TIMEOUT` 参数，增加超时时间。

### JSON解析错误

可能是模型输出格式不正确，可以：
- 尝试不同的模型
- 调整Prompt中的格式要求
- 检查代码长度是否超过限制

## License

MIT
