"""
Lesson 5: Skill 组合与链式调用
学习目标:
1. 理解 Skill 依赖关系管理
2. 掌握 LCEL 链式调用
3. 学习并行执行策略
4. 实现数据流转设计
"""

from langchain_core.tools import tool
from pydantic import BaseModel, Field
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from typing import List, Dict, Any, Optional
import asyncio


# ========== 基础 Skills ==========

@tool
def search_flights(origin: str, destination: str, date: str) -> List[Dict]:
    """搜索航班"""
    return [
        {"flight": "CA1234", "price": 1200, "duration": "2h30m"},
        {"flight": "MU5678", "price": 980, "duration": "3h15m"},
        {"flight": "CZ9012", "price": 1350, "duration": "2h45m"}
    ]


@tool
def search_hotels(city: str, checkin: str, checkout: str) -> List[Dict]:
    """搜索酒店"""
    return [
        {"name": "北京酒店", "price": 500, "rating": 4.5},
        {"name": "上海宾馆", "price": 450, "rating": 4.0},
        {"name": "杭州旅社", "price": 380, "rating": 3.8}
    ]


@tool
def search_attractions(city: str) -> List[Dict]:
    """搜索景点"""
    return [
        {"name": "长城", "price": 50, "rating": 5.0},
        {"name": "故宫", "price": 60, "rating": 4.9},
        {"name": "天坛", "price": 35, "rating": 4.6}
    ]


@tool
def calculate_total(flight_price: float, hotel_price: float, days: int) -> float:
    """计算总费用"""
    return flight_price + (hotel_price * days)


# ========== Skill 链式调用 ==========

class TravelPlanner:
    """旅行规划器 - Skill 组合示例"""
    
    def __init__(self):
        self.flights_tool = search_flights
        self.hotels_tool = search_hotels
        self.attractions_tool = search_attractions
        self.calculate_tool = calculate_total
    
    def plan_trip_sequential(self, params: Dict) -> Dict:
        """顺序执行 - 串行方式"""
        print("\n🔄 顺序执行模式")
        
        # 1. 搜索航班
        print("1. 搜索航班...")
        flights = self.flights_tool.invoke(params)
        cheapest_flight = min(flights, key=lambda x: x['price'])
        
        # 2. 搜索酒店
        print("2. 搜索酒店...")
        hotels = self.hotels_tool.invoke(params)
        cheapest_hotel = min(hotels, key=lambda x: x['price'])
        
        # 3. 搜索景点
        print("3. 搜索景点...")
        attractions = self.attractions_tool.invoke({"city": params['destination']})
        top_attraction = max(attractions, key=lambda x: x['rating'])
        
        # 4. 计算费用
        print("4. 计算总费用...")
        total = self.calculate_tool.invoke({
            "flight_price": cheapest_flight['price'],
            "hotel_price": cheapest_hotel['price'],
            "days": params.get('days', 3)
        })
        
        return {
            "flight": cheapest_flight,
            "hotel": cheapest_hotel,
            "attraction": top_attraction,
            "total_cost": total
        }
    
    def plan_trip_parallel(self, params: Dict) -> Dict:
        """并行执行"""
        print("\n⚡ 并行执行模式")
        
        # 并行搜索所有信息
        print("同时搜索航班、酒店和景点...")
        
        tasks = [
            self.flights_tool.invoke(params),
            self.hotels_tool.invoke(params),
            self.attractions_tool.invoke({"city": params['destination']})
        ]
        
        flights, hotels, attractions = tasks
        
        # 选择最优方案
        cheapest_flight = min(flights, key=lambda x: x['price'])
        cheapest_hotel = min(hotels, key=lambda x: x['price'])
        top_attraction = max(attractions, key=lambda x: x['rating'])
        
        total = self.calculate_tool.invoke({
            "flight_price": cheapest_flight['price'],
            "hotel_price": cheapest_hotel['price'],
            "days": params.get('days', 3)
        })
        
        return {
            "flight": cheapest_flight,
            "hotel": cheapest_hotel,
            "attraction": top_attraction,
            "total_cost": total
        }


# ========== 复杂的数据流转 ==========

class DataFlowProcessor:
    """数据流转处理器"""
    
    def __init__(self):
        self.chain = None
    
    def build_pipeline(self):
        """构建数据处理管道"""
        # 步骤 1: 数据提取
        def extract_data(input_data):
            return {
                "raw_data": input_data,
                "processed": False
            }
        
        # 步骤 2: 数据验证
        def validate_data(data):
            if not data.get("raw_data"):
                raise ValueError("数据为空")
            return {**data, "validated": True}
        
        # 步骤 3: 数据转换
        def transform_data(data):
            raw = data["raw_data"]
            transformed = {
                "uppercase": raw.upper(),
                "reversed": raw[::-1],
                "length": len(raw)
            }
            return {**data, "transformed": transformed, "processed": True}
        
        # 步骤 4: 数据聚合
        def aggregate_data(data):
            return {
                "input": data["raw_data"],
                "uppercase": data["transformed"]["uppercase"],
                "reversed": data["transformed"]["reversed"],
                "length": data["transformed"]["length"],
                "status": "completed"
            }
        
        # 构建链
        chain = (
            extract_data
            | validate_data
            | transform_data
            | aggregate_data
        )
        
        self.chain = chain
        return chain
    
    def process(self, input_data: str) -> Dict:
        """处理数据"""
        if not self.chain:
            self.build_pipeline()
        return self.chain.invoke(input_data)


# ========== 条件分支 Skill 组合 ==========

class ConditionalPlanner:
    """条件分支规划器"""
    
    @tool
    def check_budget(self, budget: float, estimated_cost: float) -> str:
        """检查预算"""
        if budget >= estimated_cost:
            return "affordable"
        elif budget >= estimated_cost * 0.8:
            return "tight"
        else:
            return "insufficient"
    
    def plan_with_budget(self, params: Dict) -> Dict:
        """根据预算制定计划"""
        budget = params.get('budget', 2000)
        
        # 先估算成本
        planner = TravelPlanner()
        plan = planner.plan_trip_parallel(params)
        estimated_cost = plan['total_cost']
        
        # 检查预算
        budget_status = self.check_budget.invoke({
            "budget": budget,
            "estimated_cost": estimated_cost
        })
        
        # 根据预算状态调整计划
        if budget_status == "affordable":
            plan["recommendation"] = "预算充足，推荐升级服务"
            plan["hotel_upgraded"] = True
        elif budget_status == "tight":
            plan["recommendation"] = "预算紧张，建议控制额外支出"
            plan["hotel_upgraded"] = False
        else:
            plan["recommendation"] = "预算不足，建议调整行程或增加预算"
            plan["hotel_upgraded"] = False
        
        plan["budget_status"] = budget_status
        return plan


# ========== Skill 依赖管理 ==========

class DependencyManager:
    """依赖关系管理器"""
    
    def __init__(self):
        self.skill_dependencies = {}
        self.skill_results = {}
    
    def register_skill(self, name: str, skill, dependencies: List[str] = None):
        """注册 Skill 及其依赖"""
        self.skill_dependencies[name] = {
            "skill": skill,
            "dependencies": dependencies or []
        }
    
    def resolve_order(self) -> List[str]:
        """解析执行顺序（拓扑排序）"""
        from collections import defaultdict, deque
        
        # 构建依赖图
        graph = defaultdict(list)
        in_degree = defaultdict(int)
        
        for skill_name in self.skill_dependencies:
            in_degree[skill_name] = 0
        
        for skill_name, info in self.skill_dependencies.items():
            for dep in info["dependencies"]:
                graph[dep].append(skill_name)
                in_degree[skill_name] += 1
        
        # 拓扑排序
        queue = deque([s for s in in_degree if in_degree[s] == 0])
        result = []
        
        while queue:
            skill = queue.popleft()
            result.append(skill)
            
            for neighbor in graph[skill]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)
        
        if len(result) != len(self.skill_dependencies):
            raise ValueError("存在循环依赖")
        
        return result
    
    def execute(self, params: Dict) -> Dict:
        """按依赖顺序执行"""
        order = self.resolve_order()
        print(f"\n📋 执行顺序: {' → '.join(order)}")
        
        for skill_name in order:
            skill_info = self.skill_dependencies[skill_name]
            skill = skill_info["skill"]
            
            # 检查依赖
            if skill_info["dependencies"]:
                print(f"执行 {skill_name} (依赖: {', '.join(skill_info['dependencies'])})")
            else:
                print(f"执行 {skill_name}")
            
            # 传递依赖的结果
            exec_params = params.copy()
            for dep in skill_info["dependencies"]:
                exec_params[f"{dep}_result"] = self.skill_results[dep]
            
            # 执行并存储结果
            result = skill.invoke(exec_params)
            self.skill_results[skill_name] = result
            print(f"  结果: {result}")
        
        return self.skill_results


# ========== 使用示例 ==========

def example_1_sequential_execution():
    """示例 1: 顺序执行"""
    print("\n" + "="*60)
    print("示例 1: Skill 顺序执行")
    print("="*60)
    
    planner = TravelPlanner()
    params = {
        "origin": "北京",
        "destination": "上海",
        "date": "2024-04-01",
        "checkin": "2024-04-01",
        "checkout": "2024-04-03",
        "days": 3
    }
    
    result = planner.plan_trip_sequential(params)
    
    print("\n规划结果:")
    print(f"✈️  航班: {result['flight']['flight']} - ¥{result['flight']['price']}")
    print(f"🏨 酒店: {result['hotel']['name']} - ¥{result['hotel']['price']}/晚")
    print(f"📍 景点: {result['attraction']['name']} - ¥{result['attraction']['price']}")
    print(f"💰 总费用: ¥{result['total_cost']}")


def example_2_parallel_execution():
    """示例 2: 并行执行"""
    print("\n" + "="*60)
    print("示例 2: Skill 并行执行")
    print("="*60)
    
    planner = TravelPlanner()
    params = {
        "origin": "北京",
        "destination": "上海",
        "date": "2024-04-01",
        "checkin": "2024-04-01",
        "checkout": "2024-04-03",
        "days": 3
    }
    
    result = planner.plan_trip_parallel(params)
    
    print("\n规划结果:")
    print(f"✈️  航班: {result['flight']['flight']} - ¥{result['flight']['price']}")
    print(f"🏨 酒店: {result['hotel']['name']} - ¥{result['hotel']['price']}/晚")
    print(f"📍 景点: {result['attraction']['name']} - ¥{result['attraction']['price']}")
    print(f"💰 总费用: ¥{result['total_cost']}")


def example_3_data_flow():
    """示例 3: 数据流转"""
    print("\n" + "="*60)
    print("示例 3: 数据流转管道")
    print("="*60)
    
    processor = DataFlowProcessor()
    processor.build_pipeline()
    
    input_text = "Hello World"
    result = processor.process(input_text)
    
    print(f"\n输入: {result['input']}")
    print(f"大写: {result['uppercase']}")
    print(f"反转: {result['reversed']}")
    print(f"长度: {result['length']}")
    print(f"状态: {result['status']}")


def example_4_conditional():
    """示例 4: 条件分支"""
    print("\n" + "="*60)
    print("示例 4: 条件分支")
    print("="*60)
    
    planner = ConditionalPlanner()
    
    # 充足预算
    print("\n情况 1: 充足预算 (¥3000)")
    params1 = {
        "origin": "北京",
        "destination": "上海",
        "date": "2024-04-01",
        "checkin": "2024-04-01",
        "checkout": "2024-04-03",
        "days": 3,
        "budget": 3000
    }
    result1 = planner.plan_with_budget(params1)
    print(f"预算状态: {result1['budget_status']}")
    print(f"建议: {result1['recommendation']}")
    
    # 紧张预算
    print("\n" + "-"*60)
    print("\n情况 2: 紧张预算 (¥1800)")
    params2 = {
        "origin": "北京",
        "destination": "上海",
        "date": "2024-04-01",
        "checkin": "2024-04-01",
        "checkout": "2024-04-03",
        "days": 3,
        "budget": 1800
    }
    result2 = planner.plan_with_budget(params2)
    print(f"预算状态: {result2['budget_status']}")
    print(f"建议: {result2['recommendation']}")


def example_5_dependencies():
    """示例 5: 依赖管理"""
    print("\n" + "="*60)
    print("示例 5: Skill 依赖管理")
    print("="*60)
    
    manager = DependencyManager()
    
    # 注册 Skills 及其依赖
    manager.register_skill("search_flights", search_flights, [])
    manager.register_skill("search_hotels", search_hotels, [])
    manager.register_skill("calculate_total", calculate_total, ["search_flights", "search_hotels"])
    manager.register_skill("generate_plan", TravelPlanner(), ["search_flights", "search_hotels", "calculate_total"])
    
    # 执行
    params = {
        "origin": "北京",
        "destination": "上海",
        "date": "2024-04-01",
        "checkin": "2024-04-01",
        "checkout": "2024-04-03",
        "days": 3
    }
    
    results = manager.execute(params)
    print("\n所有 Skill 执行完成！")


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 5: Skill 组合与链式调用".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_sequential_execution()
    example_2_parallel_execution()
    example_3_data_flow()
    example_4_conditional()
    example_5_dependencies()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
