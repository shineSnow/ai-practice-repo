import os
from langchain_classic.chat_models import init_chat_model
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

# 定义结构化输出模型
class StoryOutput(BaseModel):
    """故事的结构化输出"""
    title: str = Field(description="故事的标题")
    outline: str = Field(description="故事的大纲，包括背景、冲突、解决方案、结局")
    content: str = Field(description="故事的正文内容")

# LLM = ChatOpenAI(model="deepseek-chat",api_key=os.getenv("DEEPSEEK_API_KEY"),base_url="https://api.deepseek.com/v1")
LLM = init_chat_model(model="deepseek-chat",api_key=os.getenv("DEEPSEEK_API_KEY"),base_url="https://api.deepseek.com/v1")

# 使用 with_structured_output 设置结构化输出
structured_llm = LLM.with_structured_output(StoryOutput)

# 一次性生成完整故事
story_prompt = ChatPromptTemplate.from_template("""
【指令】
请你创作一篇关于{topic}，字数约3000字。要求逻辑自洽，情节紧凑，并蕴含深刻主题。
【故事核心框架】

类型与基调：硬科幻风格，基调偏向严肃、悬疑，带有对宇宙法则的哲思。
核心冲突：基于"猜疑链"与"技术爆炸"概念。人类首次接收到一个遥远外星文明发来的、看似友好的技术蓝图包。然而，地球科学界围绕是否应该按此蓝图建造一个巨型装置（"共鸣器"）产生分裂：一方认为这是文明的飞跃契机；另一方则怀疑这是某种未知的"宇宙陷阱"或武器前奏。
主角设定：李映，一位年轻但极具声望的量子物理学家，也是"谨慎派"的代表。他性格多疑但富有责任感，动机是防止人类因冒进而遭遇灭顶之灾。

【进阶世界观与主题】

外星文明设定：发送蓝图的文明被称为"默言者"。人类对其几乎一无所知，仅从信号特征推测其科技水平远超人类（可能达到卡尔达肖夫II型文明水平，能利用恒星级别能量）。他们的沟通方式极度简洁，只发送数据，从不解释。
独特科技概念："共鸣器"并非传统引擎或武器。根据蓝图，它旨在与宇宙的"底层量子海"产生共振。支持者认为它能提供无限清洁能源；反对者（如李映）担心共振会像"二向箔"一样，不可逆地改变太阳系局部的物理规律（例如，缓慢提高普朗克常数，最终使所有化学反应停止）。
核心主题：探讨在"黑暗森林"般的宇宙中，面对远超自身的智慧时，信任的代价与理性的边界。人类应基于恐惧而永远封闭，还是为了一丝进步的希望而承担毁灭的风险？
叙事技巧：采用李映的第一人称视角，增强临场感与内心挣扎的描写。故事开头直接从全球议会就"共鸣器"项目进行最终表决的紧张时刻切入，通过李映的回忆和调查闪回，逐步揭示"默言者"信号的诡异之处和他发现的潜在风险证据。要求描写注重实验室细节、数据争论的学术感，以及最终抉择时的巨大心理压力。

【输出要求】
请生成包含完整起承转合的故事，结局可以是开放式的，留给读者思考。在保持科学严谨想象的同时，确保人物情感真实动人。
""")

story_chain = story_prompt | structured_llm

# 流式生成并收集完整结果
title, outline, content = "", "", ""
index = 0
with open("story.txt", "a", encoding="utf-8") as f:
    for chunk in story_chain.stream({"topic": "地球与外星文明的科幻短篇小说"}):
        index += 1
        # 流式打印
        print(chunk)
        if hasattr(chunk, "title"):
            title = chunk.title

        if hasattr(chunk, "outline"):
            outline = chunk.outline

        if hasattr(chunk, "content"):
            content += chunk.content

        if index == 9:
            break

    f.write(f"标题{title}\n\n")
    f.write(f"大纲{outline}\n\n")
    f.write(f"正文{content}\n\n")



print(f"\n\n完整故事已保存到 story.txt")