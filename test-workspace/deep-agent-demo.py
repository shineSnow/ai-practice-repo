import os
from urllib.request import urlopen

from deepagents import create_deep_agent
from deepagents.backends.utils import create_file_data
from langchain.chat_models import init_chat_model
from langchain_daytona import DaytonaSandbox
from langchain_modal import ModalSandbox
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver

# model = ChatOpenAI(model="qwen3.5-flash",api_key=os.getenv("DASHSCOPE_API_KEY"),base_url="https://dashscope.aliyun.com/compatible-mode/v1")
model = init_chat_model(model="deepseek-chat",api_key=os.getenv("DEEPSEEK_API_KEY"),base_url="https://api.deepseek.com/v1")

res = model.invoke("你好")
print(res)


checkpointer = MemorySaver()

skill_url = "https://raw.githubusercontent.com/langchain-ai/deepagents/refs/heads/main/libs/cli/examples/skills/langgraph-docs/SKILL.md"
with urlopen(skill_url) as response:
    skill_content = response.read().decode('utf-8')

skills_files = {
    "/skills/langgraph-docs/SKILL.md": create_file_data(skill_content)
}

agent = create_deep_agent(
    model=model,
    skills=["/skills/"],
    checkpointer=checkpointer,
)

result = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "What is langgraph?",
            }
        ],
        # Seed the default StateBackend's in-state filesystem (virtual paths must start with "/").
        "files": skills_files
    },
    print_mode=["messages"],
    config={"configurable": {"thread_id": "12345"}},
)
print(result)