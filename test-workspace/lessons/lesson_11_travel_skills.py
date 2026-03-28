"""
Lesson 11: 旅游智能体 Skill 系统
学习目标:
1. 设计旅游相关 Skill 集合
2. 构建 Skill 编排层
3. 实现智能 Skill 选择
4. 创建完整的旅游规划系统
"""

from langchain_core.tools import tool
from langchain_core.pydantic_v1 import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import random


# ========== 旅游数据模型 ==========

class Attraction(BaseModel):
    """景点信息"""
    name: str
    description: str
    rating: float
    price: float
    recommended_time: str
    category: str


class Restaurant(BaseModel):
    """餐厅信息"""
    name: str
    cuisine: str
    price_level: int  # 1-5
    rating: float
    address: str


class Hotel(BaseModel):
    """酒店信息"""
    name: str
    star_rating: int
    price_per_night: float
    rating: float
    location: str


class Flight(BaseModel):
    """航班信息"""
    airline: str
    flight_number: str
    departure_time: str
    arrival_time: str
    price: float
    duration: str


class TravelPlan(BaseModel):
    """旅行计划"""
    city: str
    budget: float
    days: int
    start_date: str
    attractions: List[Attraction]
    restaurants: List[Restaurant]
    hotel: Optional[Hotel]
    flight: Optional[Flight]
    estimated_cost: float


# ========== 数据库（模拟）==========

class TravelDatabase:
    """旅游数据库（模拟）"""
    
    def __init__(self):
        self.cities = {
            "北京": {
                "attractions": [
                    Attraction(
                        name="故宫",
                        description="中国明清两代的皇家宫殿，世界文化遗产",
                        rating=4.9,
                        price=60,
                        recommended_time="3-4小时",
                        category="历史文化"
                    ),
                    Attraction(
                        name="长城",
                        description="世界七大奇迹之一，中国古代军事防御工程",
                        rating=5.0,
                        price=50,
                        recommended_time="半天",
                        category="历史文化"
                    ),
                    Attraction(
                        name="天坛",
                        description="明清皇帝祭天的场所，中国古代建筑杰作",
                        rating=4.6,
                        price=35,
                        recommended_time="2-3小时",
                        category="历史文化"
                    ),
                    Attraction(
                        name="颐和园",
                        description="中国古典园林之首，皇家园林博物馆",
                        rating=4.7,
                        price=30,
                        recommended_time="3-4小时",
                        category="自然风光"
                    ),
                    Attraction(
                        name="798艺术区",
                        description="当代艺术聚集地，工业遗产改造的文化区",
                        rating=4.4,
                        price=0,
                        recommended_time="2-3小时",
                        category="艺术文化"
                    )
                ],
                "restaurants": [
                    Restaurant(
                        name="全聚德烤鸭店",
                        cuisine="北京菜",
                        price_level=4,
                        rating=4.5,
                        address="前门大街"
                    ),
                    Restaurant(
                        name="东来顺",
                        cuisine="北京菜",
                        price_level=3,
                        rating=4.3,
                        address="王府井大街"
                    ),
                    Restaurant(
                        name="大董烤鸭",
                        cuisine="北京菜",
                        price_level=5,
                        rating=4.7,
                        address="三里屯"
                    ),
                    Restaurant(
                        name="护国寺小吃",
                        cuisine="小吃",
                        price_level=1,
                        rating=4.2,
                        address="护国寺街"
                    ),
                    Restaurant(
                        name="海底捞",
                        cuisine="火锅",
                        price_level=3,
                        rating=4.6,
                        address="多地点"
                    )
                ],
                "hotels": [
                    Hotel(
                        name="北京饭店",
                        star_rating=5,
                        price_per_night=1500,
                        rating=4.6,
                        location="王府井"
                    ),
                    Hotel(
                        name="北京国贸大酒店",
                        star_rating=5,
                        price_per_night=1800,
                        rating=4.7,
                        location="国贸"
                    ),
                    Hotel(
                        name="如家酒店",
                        star_rating=3,
                        price_per_night=300,
                        rating=4.0,
                        location="多地点"
                    ),
                    Hotel(
                        name="7天连锁酒店",
                        star_rating=3,
                        price_per_night=280,
                        rating=3.9,
                        location="多地点"
                    )
                ]
            },
            "上海": {
                "attractions": [
                    Attraction(
                        name="外滩",
                        description="上海标志性景点，万国建筑博览群",
                        rating=4.8,
                        price=0,
                        recommended_time="2-3小时",
                        category="城市风光"
                    ),
                    Attraction(
                        name="东方明珠",
                        description="上海地标建筑，可俯瞰全市景观",
                        rating=4.6,
                        price=220,
                        recommended_time="2-3小时",
                        category="城市风光"
                    ),
                    Attraction(
                        name="豫园",
                        description="明代私家园林，江南园林典范",
                        rating=4.5,
                        price=40,
                        recommended_time="2-3小时",
                        category="历史文化"
                    ),
                    Attraction(
                        name="迪士尼乐园",
                        description="中国大陆首座迪士尼主题乐园",
                        rating=4.7,
                        price=499,
                        recommended_time="全天",
                        category="主题乐园"
                    )
                ],
                "restaurants": [
                    Restaurant(
                        name="小杨生煎",
                        cuisine="上海菜",
                        price_level=1,
                        rating=4.4,
                        address="多地点"
                    ),
                    Restaurant(
                        name="南翔馒头店",
                        cuisine="上海菜",
                        price_level=2,
                        rating=4.3,
                        address="豫园"
                    ),
                    Restaurant(
                        name="外滩3号",
                        cuisine="西餐",
                        price_level=5,
                        rating=4.5,
                        address="外滩"
                    )
                ],
                "hotels": [
                    Hotel(
                        name="上海外滩华尔道夫酒店",
                        star_rating=5,
                        price_per_night=2500,
                        rating=4.8,
                        location="外滩"
                    ),
                    Hotel(
                        name="上海浦东丽思卡尔顿酒店",
                        star_rating=5,
                        price_per_night=2200,
                        rating=4.7,
                        location="陆家嘴"
                    )
                ]
            },
            "杭州": {
                "attractions": [
                    Attraction(
                        name="西湖",
                        description="中国十大风景名胜之一，世界文化遗产",
                        rating=4.9,
                        price=0,
                        recommended_time="半天",
                        category="自然风光"
                    ),
                    Attraction(
                        name="灵隐寺",
                        description="中国佛教名寺，千年古刹",
                        rating=4.7,
                        price=75,
                        recommended_time="2-3小时",
                        category="宗教文化"
                    ),
                    Attraction(
                        name="雷峰塔",
                        description="西湖十景之一，与白娘子传说相关",
                        rating=4.5,
                        price=40,
                        recommended_time="1-2小时",
                        category="历史文化"
                    )
                ],
                "restaurants": [
                    Restaurant(
                        name="楼外楼",
                        cuisine="杭帮菜",
                        price_level=4,
                        rating=4.6,
                        address="孤山路"
                    ),
                    Restaurant(
                        name="知味观",
                        cuisine="杭帮菜",
                        price_level=3,
                        rating=4.5,
                        address="多地点"
                    )
                ],
                "hotels": [
                    Hotel(
                        name="杭州西湖国宾馆",
                        star_rating=5,
                        price_per_night=1800,
                        rating=4.8,
                        location="西湖"
                    )
                ]
            }
        }
    
    def get_city_attractions(self, city: str, limit: int = 5) -> List[Attraction]:
        """获取城市景点"""
        city_data = self.cities.get(city)
        if not city_data:
            return []
        return city_data["attractions"][:limit]
    
    def get_city_restaurants(self, city: str, limit: int = 5) -> List[Restaurant]:
        """获取城市餐厅"""
        city_data = self.cities.get(city)
        if not city_data:
            return []
        return city_data["restaurants"][:limit]
    
    def get_city_hotels(self, city: str, limit: int = 5) -> List[Hotel]:
        """获取城市酒店"""
        city_data = self.cities.get(city)
        if not city_data:
            return []
        return city_data["hotels"][:limit]


# ========== 旅游 Skills ==========

class TravelSkills:
    """旅游 Skills 集合"""
    
    def __init__(self):
        self.db = TravelDatabase()
    
    @tool
    def search_attractions(self, city: str, category: Optional[str] = None, limit: int = 5) -> str:
        """
        搜索城市景点
        
        Args:
            city: 城市名称
            category: 景点类别（可选）
            limit: 返回数量限制
        
        Returns:
            景点列表
        """
        attractions = self.db.get_city_attractions(city, limit)
        
        if category:
            attractions = [a for a in attractions if a.category == category]
        
        if not attractions:
            return f"未找到 {city} 的景点信息"
        
        output = f"📍 {city} 推荐景点:\n"
        for i, attr in enumerate(attractions, 1):
            output += f"\n{i}. {attr.name}\n"
            output += f"   描述: {attr.description}\n"
            output += f"   评分: {attr.rating}⭐ | 门票: ¥{attr.price}\n"
            output += f"   建议游览时间: {attr.recommended_time}\n"
            output += f"   类别: {attr.category}\n"
        
        return output
    
    @tool
    def search_restaurants(self, city: str, cuisine: Optional[str] = None, price_level: Optional[int] = None, limit: int = 5) -> str:
        """
        搜索城市餐厅
        
        Args:
            city: 城市名称
            cuisine: 菜系（可选）
            price_level: 价格等级 1-5（可选）
            limit: 返回数量限制
        
        Returns:
            餐厅列表
        """
        restaurants = self.db.get_city_restaurants(city, limit)
        
        if cuisine:
            restaurants = [r for r in restaurants if r.cuisine == cuisine]
        if price_level:
            restaurants = [r for r in restaurants if r.price_level == price_level]
        
        if not restaurants:
            return f"未找到 {city} 的餐厅信息"
        
        output = f"🍜 {city} 推荐餐厅:\n"
        for i, rest in enumerate(restaurants, 1):
            price_symbol = "¥" * rest.price_level
            output += f"\n{i}. {rest.name}\n"
            output += f"   菜系: {rest.cuisine} | 价格等级: {price_symbol}\n"
            output += f"   评分: {rest.rating}⭐ | 地址: {rest.address}\n"
        
        return output
    
    @tool
    def search_hotels(self, city: str, star_rating: Optional[int] = None, budget_per_night: Optional[float] = None, limit: int = 5) -> str:
        """
        搜索城市酒店
        
        Args:
            city: 城市名称
            star_rating: 星级（可选）
            budget_per_night: 每晚预算（可选）
            limit: 返回数量限制
        
        Returns:
            酒店列表
        """
        hotels = self.db.get_city_hotels(city, limit)
        
        if star_rating:
            hotels = [h for h in hotels if h.star_rating == star_rating]
        if budget_per_night:
            hotels = [h for h in hotels if h.price_per_night <= budget_per_night]
        
        if not hotels:
            return f"未找到 {city} 的酒店信息"
        
        output = f"🏨 {city} 推荐酒店:\n"
        for i, hotel in enumerate(hotels, 1):
            stars = "⭐" * hotel.star_rating
            output += f"\n{i}. {hotel.name}\n"
            output += f"   星级: {stars} | 价格: ¥{hotel.price_per_night}/晚\n"
            output += f"   评分: {hotel.rating}⭐ | 位置: {hotel.location}\n"
        
        return output
    
    @tool
    def check_weather(self, city: str, days: int = 3) -> str:
        """
        查询城市天气
        
        Args:
            city: 城市名称
            days: 查询天数
        
        Returns:
            天气预报
        """
        # 模拟天气数据
        weather_data = {
            "北京": {"temp": 18, "condition": "多云", "humidity": 65},
            "上海": {"temp": 22, "condition": "晴", "humidity": 70},
            "杭州": {"temp": 20, "condition": "小雨", "humidity": 75}
        }
        
        data = weather_data.get(city, {"temp": 25, "condition": "晴", "humidity": 60})
        
        output = f"🌤️  {city} 未来 {days} 天天气预报:\n"
        output += f"温度: {data['temp']}°C\n"
        output += f"天气: {data['condition']}\n"
        output += f"湿度: {data['humidity']}%\n"
        output += f"\n💡 建议: {'适宜出行' if data['condition'] != '雨' else '带好雨具'}"
        
        return output
    
    @tool
    def calculate_budget(self, city: str, days: int, budget: float) -> str:
        """
        计算旅行预算
        
        Args:
            city: 城市名称
            days: 天数
            budget: 总预算
        
        Returns:
            预算分析
        """
        attractions = self.db.get_city_attractions(city, 3)
        restaurants = self.db.get_city_restaurants(city, 3)
        hotels = self.db.get_city_hotels(city, 1)
        
        # 估算费用
        attractions_cost = sum(a.price for a in attractions)
        food_cost_per_day = sum(r.price_level * 50 for r in restaurants[:2])
        hotel_cost = hotels[0].price_per_night if hotels else 500
        total_cost = attractions_cost + (food_cost_per_day * days) + (hotel_cost * days)
        
        remaining = budget - total_cost
        
        output = f"💰 预算分析 ({city}, {days}天):\n"
        output += f"\n预估费用:\n"
        output += f"  景点门票: ¥{attractions_cost}\n"
        output += f"  餐饮费用: ¥{food_cost_per_day * days}\n"
        output += f"  住宿费用: ¥{hotel_cost * days}\n"
        output += f"  总计: ¥{total_cost}\n"
        output += f"\n预算: ¥{budget}\n"
        output += f"剩余: ¥{remaining:.2f}\n"
        
        if remaining > 0:
            output += f"\n✅ 预算充足，还可以安排其他活动"
        elif remaining > -500:
            output += f"\n⚠️  预算紧张，建议调整行程"
        else:
            output += f"\n❌ 预算不足，建议减少天数或更换目的地"
        
        return output
    
    @tool
    def create_itinerary(self, city: str, days: int, interests: List[str]) -> str:
        """
        创建旅行行程
        
        Args:
            city: 城市名称
            days: 天数
            interests: 兴趣标签列表
        
        Returns:
            旅行行程
        """
        attractions = self.db.get_city_attractions(city, 5)
        restaurants = self.db.get_city_restaurants(city, 5)
        
        # 根据兴趣筛选景点
        filtered_attractions = []
        for attr in attractions:
            if any(interest in attr.category or interest in attr.description for interest in interests):
                filtered_attractions.append(attr)
        
        if not filtered_attractions:
            filtered_attractions = attractions[:3]
        
        # 生成行程
        output = f"🗓️  {city} {days}日游行程安排:\n"
        output += "=" * 60 + "\n"
        
        for day in range(1, days + 1):
            output += f"\n第 {day} 天:\n"
            output += "-" * 40 + "\n"
            
            # 上午
            if filtered_attractions:
                morning_attr = filtered_attractions[(day - 1) % len(filtered_attractions)]
                output += f"🌅 上午: 游览 {morning_attr.name}\n"
                output += f"   {morning_attr.description}\n"
                output += f"   建议游览时间: {morning_attr.recommended_time}\n"
            
            # 午餐
            if restaurants:
                lunch = restaurants[(day - 1) % len(restaurants)]
                output += f"\n🍽️  午餐: {lunch.name}\n"
                output += f"   {lunch.cuisine} | {lunch.address}\n"
            
            # 下午
            if len(filtered_attractions) > 1:
                afternoon_attr = filtered_attractions[day % len(filtered_attractions)]
                output += f"\n🌞 下午: 游览 {afternoon_attr.name}\n"
                output += f"   {afternoon_attr.description}\n"
            
            # 晚餐
            if len(restaurants) > 1:
                dinner = restaurants[day % len(restaurants)]
                output += f"\n🍲 晚餐: {dinner.name}\n"
                output += f"   {dinner.cuisine} | {dinner.address}\n"
            
            output += "\n"
        
        return output


# ========== Skill 编排器 ==========

class TravelOrchestrator:
    """旅行规划编排器"""
    
    def __init__(self):
        self.skills = TravelSkills()
    
    def plan_complete_trip(self, params: Dict) -> Dict:
        """
        规划完整旅行
        
        Args:
            params: 包含 city, days, budget, interests 的字典
        
        Returns:
            完整的旅行计划
        """
        city = params["city"]
        days = params["days"]
        budget = params["budget"]
        interests = params.get("interests", ["历史文化", "自然风光"])
        
        # 1. 查询天气
        weather = self.skills.check_weather.invoke({"city": city, "days": days})
        
        # 2. 搜索景点
        attractions = self.skills.search_attractions.invoke({"city": city, "limit": 5})
        
        # 3. 搜索餐厅
        restaurants = self.skills.search_restaurants.invoke({"city": city, "limit": 5})
        
        # 4. 搜索酒店
        hotels = self.skills.search_hotels.invoke({"city": city, "budget_per_night": budget / days, "limit": 3})
        
        # 5. 计算预算
        budget_analysis = self.skills.calculate_budget.invoke({"city": city, "days": days, "budget": budget})
        
        # 6. 创建行程
        itinerary = self.skills.create_itinerary.invoke({"city": city, "days": days, "interests": interests})
        
        # 组装完整计划
        plan = {
            "city": city,
            "days": days,
            "budget": budget,
            "interests": interests,
            "weather": weather,
            "attractions": attractions,
            "restaurants": restaurants,
            "hotels": hotels,
            "budget_analysis": budget_analysis,
            "itinerary": itinerary
        }
        
        return plan
    
    def format_plan(self, plan: Dict) -> str:
        """格式化旅行计划"""
        output = f"\n{'='*60}\n"
        output += f"🧳 {plan['city']} {plan['days']}天游计划\n"
        output += f"{'='*60}\n\n"
        
        output += f"📋 基本信息:\n"
        output += f"  目的地: {plan['city']}\n"
        output += f"  天数: {plan['days']}\n"
        output += f"  预算: ¥{plan['budget']}\n"
        output += f"  兴趣: {', '.join(plan['interests'])}\n\n"
        
        output += plan["weather"] + "\n\n"
        output += plan["attractions"] + "\n\n"
        output += plan["restaurants"] + "\n\n"
        output += plan["hotels"] + "\n\n"
        output += plan["budget_analysis"] + "\n\n"
        output += plan["itinerary"] + "\n"
        
        return output


# ========== 使用示例 ==========

def example_1_basic_search():
    """示例 1: 基础搜索"""
    print("\n" + "="*60)
    print("示例 1: 基础搜索")
    print("="*60)
    
    skills = TravelSkills()
    
    # 搜索景点
    print("\n搜索北京景点:")
    print(skills.search_attractions.invoke({"city": "北京"}))
    
    # 搜索餐厅
    print("\n" + "-"*60)
    print("\n搜索上海餐厅:")
    print(skills.search_restaurants.invoke({"city": "上海", "cuisine": "上海菜"}))
    
    # 搜索酒店
    print("\n" + "-"*60)
    print("\n搜索杭州酒店:")
    print(skills.search_hotels.invoke({"city": "杭州"}))


def example_2_weather_and_budget():
    """示例 2: 天气和预算"""
    print("\n" + "="*60)
    print("示例 2: 天气和预算")
    print("="*60)
    
    skills = TravelSkills()
    
    # 查询天气
    print("\n查询天气:")
    print(skills.check_weather.invoke({"city": "北京", "days": 3}))
    
    # 计算预算
    print("\n" + "-"*60)
    print("\n计算预算:")
    print(skills.calculate_budget.invoke({"city": "北京", "days": 3, "budget": 5000}))


def example_3_create_itinerary():
    """示例 3: 创建行程"""
    print("\n" + "="*60)
    print("示例 3: 创建行程")
    print("="*60)
    
    skills = TravelSkills()
    
    itinerary = skills.create_itinerary.invoke({
        "city": "北京",
        "days": 3,
        "interests": ["历史文化", "自然风光"]
    })
    
    print(itinerary)


def example_4_complete_plan():
    """示例 4: 完整旅行计划"""
    print("\n" + "="*60)
    print("示例 4: 完整旅行计划")
    print("="*60)
    
    orchestrator = TravelOrchestrator()
    
    plan = orchestrator.plan_complete_trip({
        "city": "北京",
        "days": 3,
        "budget": 5000,
        "interests": ["历史文化", "自然风光"]
    })
    
    formatted_plan = orchestrator.format_plan(plan)
    print(formatted_plan)


def example_5_multiple_cities():
    """示例 5: 多城市对比"""
    print("\n" + "="*60)
    print("示例 5: 多城市对比")
    print("="*60)
    
    skills = TravelSkills()
    cities = ["北京", "上海", "杭州"]
    budget = 3000
    days = 2
    
    print(f"\n对比 {len(cities)} 个城市的 2 天游（预算 ¥{budget}）:\n")
    
    for city in cities:
        print(f"\n{'='*40}")
        print(f"📍 {city}")
        print(f"{'='*40}")
        print(skills.calculate_budget.invoke({"city": city, "days": days, "budget": budget}))


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 11: 旅游智能体 Skill 系统".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_basic_search()
    example_2_weather_and_budget()
    example_3_create_itinerary()
    example_4_complete_plan()
    example_5_multiple_cities()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
