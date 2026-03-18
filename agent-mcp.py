import asyncio
import os

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI

# llm = init_chat_model(model="deepseek-chat",api_key=os.getenv("DEEPSEEK_API_KEY"),base_url="https://api.deepseek.com/v1")
llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0.7,
        base_url='https://api.openai-proxy.org/v1',
    )
async def main():
    mcp_client = MultiServerMCPClient({
        # "chrome-devtools": {
        #     "transport": "stdio",
        #     "command": "npx",
        #     "args": ["-y", "chrome-devtools-mcp@latest"]
        # }
        "chrome-devtools": {
            # chrome-devtools-mcp 通过 npx 直接调用，使用 stdio 传输
            # --browserUrl 连接到已运行的Chrome实例，避免每次启动新的浏览器进程
            "command": "npx",
            "args": ["-y", "chrome-devtools-mcp@latest"],
            "transport": "stdio",
        }
    })
    system_prompt = """你是一个专业的浏览器自动化助手"""

    tools = await mcp_client.get_tools()

    agent = create_agent(model=llm,tools=tools,system_prompt=system_prompt)

    result = await agent.ainvoke({"messages":[HumanMessage(content="访问 https://element-plus.org/en-US/component/form 并填写Basic Form表单，填写完毕后点击创建")]})
    print(result)


if __name__ == "__main__":
    asyncio.run(main())


