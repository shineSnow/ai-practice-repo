from langchain.agents import create_agent
from langchain_deepseek import ChatDeepSeek

model = ChatDeepSeek(model_name="deepseek-chat")


agent = create_agent(model=model)

res = agent.invoke({"messages": [{"role": "user", "content": "你好，请问你好吗？"}]})
print(res)