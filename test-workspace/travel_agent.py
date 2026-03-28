import os
import sys
from typing import Iterator

from langchain.chat_models import init_chat_model
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field


# 定义结构化输出模型
class Attraction(BaseModel):
    """景点信息"""
    name: str = Field(description="景点名称")
    description: str = Field(description="景点描述和特色")
    recommended_time: str = Field(description="建议游览时长")


class Food(BaseModel):
    """美食信息"""
    name: str = Field(description="美食名称")
    description: str = Field(description="美食描述和口味特点")
    where_to_eat: str = Field(description="推荐品尝地点")


class TravelGuide(BaseModel):
    """旅游攻略信息"""
    best_season: str = Field(description="最佳旅游季节")
    recommended_days: str = Field(description="建议游玩天数")
    transportation: str = Field(description="交通方式和建议")
    tips: str = Field(description="实用建议和注意事项")


class TravelRecommendation(BaseModel):
    """旅游推荐的结构化输出"""
    city: str = Field(description="城市名称")
    attractions: list[Attraction] = Field(description="推荐景点列表")
    foods: list[Food] = Field(description="推荐美食列表")
    travel_guide: TravelGuide = Field(description="旅游攻略")


# 初始化 DeepSeek LLM
llm = init_chat_model(model="deepseek-chat",api_key=os.getenv("DEEPSEEK_API_KEY"),base_url="https://api.deepseek.com")

# 使用 with_structured_output 设置结构化输出
structured_llm = llm.with_structured_output(TravelRecommendation)

# 创建旅游推荐提示模板
travel_prompt = ChatPromptTemplate.from_template("""
你是一位专业的旅游顾问，请为用户推荐{city}的旅游信息。

请提供以下信息：
1. 推荐至少3-5个该城市最具代表性的景点，包括景点描述和建议游览时长
2. 推荐至少3-5种当地特色美食，包括美食描述和推荐品尝地点
3. 提供详细的旅游攻略，包括最佳旅游季节、建议游玩天数、交通方式和实用建议

请确保信息准确、详细且实用。
""")

# 创建旅游推荐链
travel_chain = travel_prompt | structured_llm


def get_travel_recommendation_stream(city: str) -> Iterator[TravelRecommendation]:
    """流式获取指定城市的旅游推荐
    
    Args:
        city: 城市名称
        
    Yields:
        Iterator[TravelRecommendation]: 流式输出的旅游推荐信息
    """
    try:
        for chunk in travel_chain.stream({"city": city}):
            yield chunk
    except Exception as e:
        print(f"获取旅游推荐时出错: {e}", file=sys.stderr)
        return None


def format_travel_output(recommendation: TravelRecommendation) -> str:
    """格式化输出旅游推荐信息
    
    Args:
        recommendation: TravelRecommendation 对象
        
    Returns:
        str: 格式化后的输出字符串
    """
    if not recommendation:
        return "无法获取旅游推荐信息"
    
    output = f"\n{'='*60}\n"
    output += f"🏙️  {recommendation.city} 旅游推荐\n"
    output += f"{'='*60}\n\n"
    
    # 景点推荐
    output += f"📍 热门景点\n"
    output += f"{'-'*60}\n"
    for i, attraction in enumerate(recommendation.attractions, 1):
        output += f"\n{i}. {attraction.name}\n"
        output += f"   描述: {attraction.description}\n"
        output += f"   建议游览时长: {attraction.recommended_time}\n"
    
    # 美食推荐
    output += f"\n\n🍜 特色美食\n"
    output += f"{'-'*60}\n"
    for i, food in enumerate(recommendation.foods, 1):
        output += f"\n{i}. {food.name}\n"
        output += f"   描述: {food.description}\n"
        output += f"   推荐地点: {food.where_to_eat}\n"
    
    # 旅游攻略
    output += f"\n\n📋 旅游攻略\n"
    output += f"{'-'*60}\n"
    guide = recommendation.travel_guide
    output += f"\n🌤️  最佳旅游季节: {guide.best_season}\n"
    output += f"📅 建议游玩天数: {guide.recommended_days}\n"
    output += f"🚇 交通方式: {guide.transportation}\n"
    output += f"💡 实用建议:\n"
    output += f"   {guide.tips}\n"
    
    output += f"\n{'='*60}\n"
    
    return output


def stream_travel_recommendation(city: str):
    """流式输出旅游推荐信息，实时显示
    
    Args:
        city: 城市名称
    """
    print(f"\n🏙️  {city} 旅游推荐")
    print("="*60)
    
    # 用于存储流式数据
    city_name = city
    attractions = []
    foods = []
    travel_guide = None
    
    # 流式接收数据
    for chunk in get_travel_recommendation_stream(city):
        if chunk is None:
            continue
        
        # 收集城市名称
        if hasattr(chunk, 'city') and chunk.city:
            city_name = chunk.city
        
        # 收集景点信息
        if hasattr(chunk, 'attractions') and chunk.attractions:
            for attraction in chunk.attractions:
                if attraction.name and not any(a.name == attraction.name for a in attractions):
                    attractions.append(attraction)
                    print(f"\n📍 新景点: {attraction.name}")
                    print(f"   描述: {attraction.description}")
                    print(f"   建议游览时长: {attraction.recommended_time}")
        
        # 收集美食信息
        if hasattr(chunk, 'foods') and chunk.foods:
            for food in chunk.foods:
                if food.name and not any(f.name == food.name for f in foods):
                    foods.append(food)
                    print(f"\n🍜 新美食: {food.name}")
                    print(f"   描述: {food.description}")
                    print(f"   推荐地点: {food.where_to_eat}")
        
        # 收集旅游攻略
        if hasattr(chunk, 'travel_guide') and chunk.travel_guide:
            if not travel_guide or chunk.travel_guide.best_season:
                travel_guide = chunk.travel_guide
                if travel_guide.best_season:
                    print(f"\n📋 旅游攻略信息更新")
        
        sys.stdout.flush()
    
    # 最后显示完整攻略
    if travel_guide:
        print(f"\n{'='*60}")
        print("📋 完整旅游攻略")
        print(f"{'='*60}")
        print(f"\n🌤️  最佳旅游季节: {travel_guide.best_season}")
        print(f"📅 建议游玩天数: {travel_guide.recommended_days}")
        print(f"🚇 交通方式: {travel_guide.transportation}")
        print(f"💡 实用建议:\n   {travel_guide.tips}")
    
    print(f"\n{'='*60}")
    print(f"✅ 完成！共获取 {len(attractions)} 个景点，{len(foods)} 种美食")


def main():
    """主函数，交互式查询旅游信息"""
    print("🌍 旅游智能助手 - 基于 LangChain + DeepSeek (流式输出)")
    print("="*60)
    
    while True:
        city = input("\n请输入您想了解的城市名称（输入 'quit' 退出）: ").strip()
        
        if city.lower() in ['quit', 'q', '退出']:
            print("\n感谢使用旅游智能助手，祝您旅途愉快！🎉")
            break
        
        if not city:
            print("请输入有效的城市名称")
            continue
        
        print(f"\n正在为您查询 {city} 的旅游信息...")
        stream_travel_recommendation(city)


if __name__ == "__main__":
    main()
