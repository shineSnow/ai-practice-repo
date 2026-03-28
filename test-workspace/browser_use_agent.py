import asyncio
from browser_use import Agent
from browser_use.llm.openai.chat import ChatOpenAI


async def main():
    # 使用 GPT-4
    llm = ChatOpenAI(
        model="deepseek-chat",
        temperature=0.7,
        base_url='https://deepseek.com',
    )

    agent = Agent(
        task="访问 https://element-plus.org/en-US/component/form 并填写Validation表单，按照顺序填写表单项，每一个都要填写。填写完毕后点击创建",
        llm=llm,
    )

    result = await agent.run()
    print(result)


asyncio.run(main())