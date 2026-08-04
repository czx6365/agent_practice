from typing import TypedDict, Annotated, NotRequired
from langgraph.graph.message import add_messages
import os
from pathlib import Path
import httpx
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from tavily import TavilyClient
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

#1.定义一个贯穿整个工作流的全局状态。这是一个共享的数据结构，它在图的每个节点之间传递，作为工作流的持久化上下文。
#  每个节点都可以读取该结构中的数据，并对其进行更新
class SearchState(TypedDict):
    messages:Annotated[list,add_messages]
    user_query:NotRequired[str]
    query_understanding:NotRequired[str]
    search_query:NotRequired[str]
    search_results:NotRequired[str]
    draft_answer:NotRequired[str]
    reflection:NotRequired[str]
    needs_revision:NotRequired[bool]
    final_answer:NotRequired[str]
    step:NotRequired[str]

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
os.environ.setdefault("LANGCHAIN_OPENAI_TCP_KEEPALIVE", "0")
llm_timeout = float(os.getenv("LLM_TIMEOUT", "120"))
model_name = os.getenv("LLM_MODEL_ID") or os.getenv("LOCAL_LLM_MODEL")
base_url = os.getenv("LLM_BASE_URL") or os.getenv("LOCAL_LLM_BASE_URL")
api_key = os.getenv("LLM_API_KEY") or os.getenv("LOCAL_LLM_API_KEY") or "not-needed"

if not model_name or not base_url:
    raise RuntimeError("请先在 .env 中配置 LLM_MODEL_ID/LOCAL_LLM_MODEL 和 LLM_BASE_URL/LOCAL_LLM_BASE_URL")

llm=ChatOpenAI(
    model=model_name,
    api_key=api_key,
    base_url=base_url,
    temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
    timeout=llm_timeout,
    http_client=httpx.Client(trust_env=False, timeout=llm_timeout),
    http_socket_options=(),
)
tavily_api_key = os.getenv("TAVILY_API_KEY")
tavily_client = TavilyClient(api_key=tavily_api_key) if tavily_api_key else None


def ask_llm(prompt:str)->str:
    response=llm.invoke([SystemMessage(content=prompt)])
    return response.content.strip()


def latest_human_message(messages:list)->str:
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            return msg.content
    return messages[-1].content


def parse_labeled_value(text:str,label:str,default:str)->str:
    labels=(f"{label}：",f"{label}:")
    for line in text.splitlines():
        clean_line=line.strip()
        for prefix in labels:
            if clean_line.startswith(prefix):
                return clean_line[len(prefix):].strip() or default
    return default

#理解节点
def understand_query_node(state:SearchState)->dict:
    user_message=latest_human_message(state["messages"])
    understand_prompt = f"""分析用户的查询："{user_message}"
请完成两个任务：
1. 简洁总结用户想要了解什么
2. 生成最适合搜索引擎的关键词（中英文均可，要精准）
如果用户问的是代码问题，搜索词要包含对应编程语言或框架名。

格式：
理解：[用户需求总结]
搜索词：[最佳搜索关键词]"""
    response_text=ask_llm(understand_prompt)

    search_query=parse_labeled_value(response_text,"搜索词",user_message)

    return{
        "user_query":user_message,
        "query_understanding":response_text,
        "search_query":search_query,
        "step":"understood",
        "messages":[AIMessage(content=f"我继续搜索{search_query}")]

    }

#联网搜索节点
def tavily_search_node(state:SearchState)->dict:
    search_query=state["search_query"]
    if tavily_client is None:
        return {
            "search_results": "搜索失败：未配置 TAVILY_API_KEY",
            "step": "search_failed",
            "messages": [AIMessage(content="搜索遇到问题，无法联网获取资料")]
        }

    try:
        print(f"🔍 正在搜索: {search_query}")
        # 调用tavily联网搜索
        response = tavily_client.search(
            query=search_query,
            search_depth="basic",
            max_results=5,
            include_answer=True
        )
        # 格式化搜索结果为字符串
        search_results = f"网页总结：{response.get('answer') or '无'}\n\n参考资料：\n"
        for idx, item in enumerate(response.get("results", [])):
            title=item.get("title","无标题")
            content=item.get("content","")
            url=item.get("url","")
            search_results += f"{idx+1}. {title}\n内容：{content[:300]}...\n链接：{url}\n\n"

        return {
            "search_results": search_results,
            "step": "searched",
            "messages": [AIMessage(content="搜索完成，正在整理答案...")]
        }
    except Exception as e:
        err_msg = str(e)
        return {
            "search_results": f"搜索失败：{err_msg}",
            "step": "search_failed",
            "messages": [AIMessage(content="搜索遇到问题，无法联网获取资料")]
        }



#回答节点
def response_node(state:SearchState)->dict:
    if state["step"]=="search_failed":
        fallback_prompt = f"搜索API暂时不可用，请基于您的知识回答用户的问题：\n用户问题：{state['user_query']}"
        answer = ask_llm(fallback_prompt)
    else:
        answer_prompt=f"""基于以下搜索结果为用户提供完整、准确的答案：
用户问题：{state['user_query']}
查询理解：{state['query_understanding']}
搜索结果：\n{state['search_results']}
请综合搜索结果，提供准确、有用的回答。
如果用户问的是 Python 代码或 LangGraph，请优先使用 Python 示例，不要误用 JavaScript/TypeScript。
"""
        answer = ask_llm(answer_prompt)
    return {
        "draft_answer": answer,
        "final_answer": answer,
        "step": "drafted",
        "messages": [AIMessage(content="初稿完成，正在反思答案质量...")]
    }


#反思节点
def reflect_node(state:SearchState)->dict:
    reflect_prompt=f"""你是答案质检员，请检查下面这个回答是否真正解决了用户问题。

用户问题：
{state['user_query']}

搜索结果：
{state.get('search_results','')}

待检查答案：
{state['draft_answer']}

请重点检查：
1. 是否直接回答了用户问题
2. 是否存在框架、语言或 API 用法错误
3. 是否需要补充关键步骤、代码示例或运行注意事项
4. 是否过于啰嗦或偏题

只按下面格式输出：
结论：通过/修改
反思：[一句话说明]
修改建议：[如果需要修改，写具体修改点；如果不需要，写无]"""
    reflection=ask_llm(reflect_prompt)
    first_line=next((line.strip() for line in reflection.splitlines() if line.strip()), "")
    needs_revision="修改" in first_line or "不通过" in first_line or "通过" not in first_line

    return {
        "reflection": reflection,
        "needs_revision": needs_revision,
        "step": "reflected",
        "messages": [AIMessage(content=f"反思结果：{reflection}")]
    }


def route_after_reflection(state:SearchState)->str:
    return "revise" if state.get("needs_revision") else "finalize"


#修订节点
def revise_node(state:SearchState)->dict:
    revise_prompt=f"""请根据反思意见修订答案。

用户问题：
{state['user_query']}

搜索结果：
{state.get('search_results','')}

初稿：
{state['draft_answer']}

反思意见：
{state['reflection']}

请输出修订后的最终答案。要求准确、清晰、直接回答用户问题。"""
    final_answer=ask_llm(revise_prompt)
    return {
        "final_answer": final_answer,
        "step": "revised",
        "messages": [AIMessage(content=final_answer)]
    }


#终结节点：反思通过时，把初稿作为最终答案输出到消息里
def finalize_node(state:SearchState)->dict:
    return {
        "step": "completed",
        "messages": [AIMessage(content=state["final_answer"])]
    }


def create_search_assistant():
    workflow=StateGraph(SearchState)
    # 添加节点
    workflow.add_node("understand", understand_query_node)
    workflow.add_node("search", tavily_search_node)
    workflow.add_node("answer", response_node)
    workflow.add_node("reflect", reflect_node)
    workflow.add_node("revise", revise_node)
    workflow.add_node("finalize", finalize_node)

    workflow.add_edge(START, "understand")
    workflow.add_edge("understand", "search")
    workflow.add_edge("search", "answer")
    workflow.add_edge("answer", "reflect")
    workflow.add_conditional_edges(
        "reflect",
        route_after_reflection,
        {
            "revise": "revise",
            "finalize": "finalize"
        }
    )
    workflow.add_edge("revise", END)
    workflow.add_edge("finalize", END)

    # 编译图
    memory = InMemorySaver()#LangGraph 内置内存检查点存储器
    app = workflow.compile(checkpointer=memory)
    return app

if __name__ == "__main__":
    app = create_search_assistant()
    chat_config = {"configurable": {"thread_id": "chat_001"}}

    while True:
        user_input = input("请输入你的问题（输入 exit 结束对话）：").strip()
        if user_input.lower() == "exit":
            print("对话结束")
            break
        if not user_input:
            print("问题不能为空，请重新输入！")
            continue
        
        # 执行 LangGraph 搜索助手流程
        res = app.invoke(
            {"messages": [HumanMessage(content=user_input)]},
            config=chat_config
        )

        print("\n==================== 对话完整流程 ====================")
        for msg in res["messages"]:
            if isinstance(msg, HumanMessage):
                print(f"【用户提问】{msg.content}")
            else:
                print(f"【AI流程消息】{msg.content}\n")
        print("======================================================\n")