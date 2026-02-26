# 自动文档转 PPT 工具

这是一个命令行工具，可以**自动读取文档内容**（txt / markdown / docx / pdf），并按照你的参数要求自动生成 PPT（.pptx）。

你可以选择：

- **本地规则直接生成**：根据标题 / 段落自动拆分；
- **先用 AI 生成内容结构大纲，再做 PPT**：适合你希望先“看一眼结构”，再决定是否生成或微调。

基于 Python 实现，使用 `python-pptx` 生成幻灯片。

## 安装

1. 确保本机已安装 Python 3.9+（建议 3.10+）
2. 在项目根目录安装依赖：

```bash
pip install -r requirements.txt
```

## 支持的输入格式

- **纯文本**：`.txt`
- **Markdown**：`.md`
- **Word 文档**：`.docx`
- **PDF 文档**：`.pdf`

## 使用方式

在项目根目录中运行：

```bash
python main.py 输入文件路径 [选项...]
```

常用参数（本地规则模式）：

- `input_path`（位置参数）：输入文档路径
- `--output`：输出 PPT 路径，默认 `output.pptx`
- `--title`：PPT 标题页标题
- `--subtitle`：PPT 标题页副标题
- `--strategy`：内容拆分策略
  - `auto`：根据文档中的标题（如 `# 一级标题`）拆成多页（默认）
  - `by-paragraph`：按段落均匀拆分
- `--max-bullets`：每页最多的项目符号数量（默认 5）
- `--max-chars-per-bullet`：每条项目符号最大长度，超出会自动拆分（默认 120）

示例：

```bash
python main.py ./examples/report.docx \
  --output ./examples/report.pptx \
  --title "项目汇报" \
  --subtitle "2026 Q1" \
  --strategy auto \
  --max-bullets 6 \
  --max-chars-per-bullet 100
```

## 自定义你的“要求”

你可以通过命令行参数灵活控制生成规则，满足不同场景：

- **控制每页内容多少**：通过 `--max-bullets` 和 `--max-chars-per-bullet`
- **控制拆分方式**：
  - 如果你的文档已经有较清晰的标题结构（Markdown / 报告大纲），推荐 `--strategy auto`
  - 如果是长篇纯文本，推荐 `--strategy by-paragraph`
- **指定标题页**：使用 `--title` 和 `--subtitle`

如果你有更复杂的规则（比如：按照章节类型生成不同版式），告诉我你的具体需求，我可以继续帮你扩展逻辑。

## 使用 AI 先生成内容结构大纲

如果你希望：

- 先让大模型结合文档，按照你的说明设计一个“汇报结构 / 教学结构 / 培训结构”等；
- 然后再按这个大纲自动生成 PPT，

可以使用 `--use-ai-outline` 模式（需要提前配置 `OPENAI_API_KEY` 环境变量）。

### 1. 配置 OpenAI Key

在终端中（仅示例）：

```bash
export OPENAI_API_KEY="你的_API_Key"
```

或在你的 shell 配置文件里（例如 `~/.zshrc`）永久配置。

### 2. 命令行参数（AI 大纲模式）

新增参数：

- `--use-ai-outline`：启用 AI 大纲模式
- `--outline-prompt`：用自然语言告诉 AI 你的结构要求，例如：
  - “适合给公司领导的项目汇报，突出业务价值和风险控制，控制在 15 页左右”
  - “做成培训课件结构，先背景、再概念、再步骤、再案例和 FAQ”
- `--ai-model`：用于生成大纲的模型名称（默认 `gpt-4o-mini`，可按你账号支持情况调整）

示例：

```bash
python main.py ./examples/report.docx \
  --output ./examples/report_ai.pptx \
  --title "项目汇报" \
  --subtitle "2026 Q1" \
  --use-ai-outline \
  --outline-prompt "面向高层领导的项目进展汇报，控制在 12 页左右，先总体结论，再关键指标，再风险与下一步计划。" \
  --ai-model gpt-4o-mini
```

在这个模式里，流程是：

1. 先读取文档；
2. 把文档内容 + 你的 `outline-prompt` 一起发给大模型，让它产出 JSON 结构的大纲；
3. 再根据这个大纲，逐页生成 PPT。


