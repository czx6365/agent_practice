# Code Tutor

Code Tutor 是一个命令行结构化对话 Agent，主题是 Python 代码助教。它使用 DeepSeek 的 Anthropic-compatible API，支持多轮对话，并在每轮回复后展示结构化信息。

## Python 版本

建议使用 Python 3.11 或以上版本。

## 部署与运行

下面步骤假设项目根目录是：

```text
/Users/czx/Desktop/computer selfstudy/agent_practice
```

如果放在其他位置，把命令中的路径替换成自己的项目路径即可。

### 1. 进入项目根目录

```bash
cd "/Users/czx/Desktop/computer selfstudy/agent_practice"
```

### 2. 创建并激活虚拟环境

使用 Python 自带 `venv`：

```bash
python3 -m venv venv
source venv/bin/activate
```

如果已经有可用虚拟环境，只需要激活即可。

### 3. 安装依赖

```bash
pip install anthropic python-dotenv
```

可选：如果使用 `uv`，也可以这样安装：

```bash
uv venv
uv pip install anthropic python-dotenv
```

### 4. 配置环境变量

本项目统一读取仓库根目录的 `.env`：

```text
/Users/czx/Desktop/computer selfstudy/agent_practice/.env
```

在项目根目录创建 `.env`，写入下面内容：

```text
ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
ANTHROPIC_AUTH_TOKEN=你的 DeepSeek API Key
ANTHROPIC_MODEL=deepseek-v4-pro[1m]
LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=1000
MAX_HISTORY=12
```

不要把真实 API Key 写进代码、README、截图或提交包里；提交时不要包含 `.env`。

### 5. 运行 Agent

```bash
cd "/Users/czx/Desktop/computer selfstudy/agent_practice/week2/Code_Tutor"
python3 main.py
```

输入 `exit` 或 `quit` 退出。

可以用 `--persona` 切换人设：

```bash
python3 main.py --persona code_tutor
python3 main.py --persona course_partner
```

### 6. 运行测试

```bash
cd "/Users/czx/Desktop/computer selfstudy/agent_practice/week2/Code_Tutor"
python3 -m unittest test_schemas.py
```

测试通过时会看到类似输出：

```text
Ran 4 tests in 0.000s
OK
```

## 常见问题

### ModuleNotFoundError: No module named 'anthropic'

说明依赖没有安装到当前 Python 环境。先确认虚拟环境已激活，再运行：

```bash
pip install anthropic python-dotenv
```

### 没有找到 API Key

说明根目录 `.env` 没有配置 `ANTHROPIC_AUTH_TOKEN`，或者当前运行路径对应的项目根目录不正确。检查：

```text
/Users/czx/Desktop/computer selfstudy/agent_practice/.env
```

### 模型调用失败，请检查 API 配置/网络

可能原因包括：

- DeepSeek API Key 无效或余额不足。
- `ANTHROPIC_BASE_URL` 写错。
- 网络无法访问 API 服务。
- `ANTHROPIC_MODEL` 模型名写错。

### 输出不是合法 JSON

程序会尝试解析模型返回的 JSON。如果解析失败，会把错误写入：

```text
logs/parse_errors.jsonl
```

## Persona 设计

本 Agent 支持两个 persona。

- `code_tutor`：Python 代码助教，帮助解释报错、分析代码逻辑、给出调试步骤和改进建议。
- `course_partner`：课程学习伙伴，帮助理解 AI Agent 课程内容、拆解作业要求、规划学习步骤。
- 两个 persona 都要求模型只输出一个 JSON 对象，包含 `reply`、`intent`、`emotion`、`next_action`、`confidence`。

## 示例交互

```text
你：我的 Python 报错 NameError: name 'x' is not defined，是什么意思？
Agent：这个报错表示你使用了一个变量 x，但 Python 找不到它的定义。通常是忘记给 x 赋值，或者变量名拼写错误，也可能是在定义之前就使用了它。请检查 x 是否在前面被赋值过，比如 x = 10。
意图：debugging | 状态：anxious | 下一步：检查代码中是否忘记给 x 赋值，或者是否写错了变量名（比如大小写不一致），确保在使用 x 之前已经定义了它。
置信度：1.00
```

## 文件说明

- `main.py`：命令行入口，维护 messages 历史，调用模型并展示结构化输出。
- `config.py`：从根目录 `.env` 读取 DeepSeek API 配置。
- `prompts.py`：定义 Code Tutor 的 role、boundary 和 JSON 输出格式。
- `schemas.py`：解析并校验模型返回的 JSON。
- `logger.py`：记录成功对话和解析失败日志。
- `persona_comparison.md`：对比两个 persona 的回答差异。
- `logs/chat_log.jsonl`：对话日志。
- `logs/parse_errors.jsonl`：解析失败日志。
