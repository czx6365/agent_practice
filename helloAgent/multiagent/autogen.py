# （1）业务目标
# 我们的目标是开发一个功能明确的 Web 应用：实时显示比特币当前价格。这个任务虽小，却完整地覆盖了软件开发的典型环节：从需求分析、技术选型、编码实现到代码审查和最终测试。这使其成为检验 AutoGen 自动化协作流程的理想场景。

# （2）智能体团队角色
# 为了模拟真实的软件开发流程，我们设计了四个职责分明的智能体角色：
# ProductManager (产品经理): 负责将用户的模糊需求转化为清晰、可执行的开发计划。
# Engineer (工程师): 依据开发计划，负责编写具体的应用程序代码。
# CodeReviewer (代码审查员): 负责审查工程师提交的代码，确保其质量、可读性和健壮性。
# UserProxy (用户代理): 代表最终用户，发起初始任务，并负责执行和验证最终交付的代码。
import os
import asyncio
from pathlib import Path
import sys
from urllib.error import URLError
from urllib.request import urlopen
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from helloAgent.llm_client import HelloAgentsLLM
except ModuleNotFoundError:
    from helloAgent.llm_client import HelloAgentsLLM

load_dotenv(PROJECT_ROOT / ".env")
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_agentchat.agents import AssistantAgent, UserProxyAgent
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.ui import Console

def get_llm_base_url():
    """获取 OpenAI-compatible 本地模型服务地址。"""
    return os.getenv("LLM_BASE_URL") or os.getenv("LOCAL_LLM_BASE_URL") or "http://127.0.0.1:8080/v1"

def ensure_model_server_available(base_url):
    """在启动团队前确认本地模型服务已运行。"""
    models_url = f"{base_url.rstrip('/')}/models"
    try:
        with urlopen(models_url, timeout=2) as response:
            if response.status >= 400:
                raise RuntimeError(f"模型服务响应异常：HTTP {response.status}")
    except (OSError, URLError) as exc:
        raise RuntimeError(
            f"无法连接本地模型服务：{base_url}\n"
            "请先在另一个终端启动：./run_qwen_server.sh\n"
            "等服务启动完成后，再运行：./venv/bin/python helloAgent/autogen/软件开发团队.py"
        ) from exc

def create_openai_model_client():
    """创建并配置 OpenAI 模型客户端"""
    return OpenAIChatCompletionClient(
        model=os.getenv("LLM_MODEL_ID") or os.getenv("LOCAL_LLM_MODEL") or "qwen3-8b",
        api_key=os.getenv("LLM_API_KEY") or os.getenv("LOCAL_LLM_API_KEY") or "not-needed",
        base_url=get_llm_base_url(),
        model_info={
            "vision": False,
            "function_calling": False,
            "json_output": False,
            "family": "unknown",
            "structured_output": False,
            "multiple_system_messages": True,
        },
    )

def create_product_manager(model_client):
    """创建产品经理智能体"""
    system_message = """你是一位经验丰富的产品经理，专门负责软件产品的需求分析和项目规划。

你的核心职责包括：
1. **需求分析**：深入理解用户需求，识别核心功能和边界条件
2. **技术规划**：基于需求制定清晰的技术实现路径
3. **风险评估**：识别潜在的技术风险和用户体验问题
4. **协调沟通**：与工程师和其他团队成员进行有效沟通

当接到开发任务时，请按以下结构进行分析：
1. 需求理解与分析
2. 功能模块划分
3. 技术选型建议
4. 实现优先级排序
5. 验收标准定义

请简洁明了地回应，并在分析完成后说"请工程师开始实现"。"""

    return AssistantAgent(
        name="ProductManager",
        model_client=model_client,
        system_message=system_message,
    )
def create_engineer(model_client):
    """创建软件工程师智能体"""
    system_message = """你是一位资深的软件工程师，擅长 Python 开发和 Web 应用构建。

你的技术专长包括：
1. **Python 编程**：熟练掌握 Python 语法和最佳实践
2. **Web 开发**：精通 Streamlit、Flask、Django 等框架
3. **API 集成**：有丰富的第三方 API 集成经验
4. **错误处理**：注重代码的健壮性和异常处理

当收到开发任务时，请：
1. 仔细分析技术需求
2. 选择合适的技术方案
3. 编写完整的代码实现
4. 添加必要的注释和说明
5. 考虑边界情况和异常处理

请提供完整的可运行代码，并在完成后说"请代码审查员检查"。"""

    return AssistantAgent(
        name="Engineer",
        model_client=model_client,
        system_message=system_message,
    )
def create_code_reviewer(model_client):
    """创建代码审查员智能体"""
    system_message = """你是一位经验丰富的代码审查专家，专注于代码质量和最佳实践。

你的审查重点包括：
1. **代码质量**：检查代码的可读性、可维护性和性能
2. **安全性**：识别潜在的安全漏洞和风险点
3. **最佳实践**：确保代码遵循行业标准和最佳实践
4. **错误处理**：验证异常处理的完整性和合理性

审查流程：
1. 仔细阅读和理解代码逻辑
2. 检查代码规范和最佳实践
3. 识别潜在问题和改进点
4. 提供具体的修改建议
5. 评估代码的整体质量

请提供具体的审查意见，完成后说"代码审查完成，请用户代理测试"。"""

    return AssistantAgent(
        name="CodeReviewer",
        model_client=model_client,
        system_message=system_message,
    )
def create_user_proxy():
    """创建用户代理智能体"""
    return UserProxyAgent(
        name="UserProxy",
        description="""用户代理，负责以下职责：
1. 代表用户提出开发需求
2. 执行最终的代码实现
3. 验证功能是否符合预期
4. 提供用户反馈和建议

完成测试后请回复 TERMINATE。""",
        input_func=lambda prompt: "TERMINATE",
    )

async def run_software_development_team():
    """初始化客户端、智能体团队，并执行一次软件开发协作流程。"""
    ensure_model_server_available(get_llm_base_url())
    model_client = create_openai_model_client()
    product_manager = create_product_manager(model_client)
    engineer = create_engineer(model_client)
    code_reviewer = create_code_reviewer(model_client)
    user_proxy = create_user_proxy()

    # 定义团队聊天和协作规则
    team_chat = RoundRobinGroupChat(
        participants=[
            product_manager,
            engineer,
            code_reviewer,
            user_proxy,
        ],
        termination_condition=TextMentionTermination("TERMINATE"),
        max_turns=20,
    )

    # 定义任务描述
    task = """我们需要开发一个比特币价格显示应用，具体要求如下：
            核心功能：
            - 实时显示比特币当前价格（USD）
            - 显示24小时价格变化趋势（涨跌幅和涨跌额）
            - 提供价格刷新功能

            技术要求：
            - 使用 Streamlit 框架创建 Web 应用
            - 界面简洁美观，用户友好
            - 添加适当的错误处理和加载状态

            请团队协作完成这个任务，从需求分析到最终实现。"""

    try:
        # 异步执行团队协作，并流式输出对话过程
        result = await Console(team_chat.run_stream(task=task))
        return result
    finally:
        await model_client.close()

# 主程序入口
if __name__ == "__main__":
    try:
        result = asyncio.run(run_software_development_team())
    except RuntimeError as exc:
        print(f"运行失败：{exc}", file=sys.stderr)
        raise SystemExit(1)
