"""
Lesson 2: LangChain Tool 体系深入
学习目标:
1. 理解 LangChain 的 Tool 体系
2. 掌握不同类型的 Tool 创建方式
3. 学习 Tool 的输入输出规范
4. 实现自定义 Tool
"""
import asyncio

from langchain_core.tools import tool, StructuredTool
from typing import Type, List, Optional
import requests
import json

from pydantic import BaseModel
from pydantic.v1 import Field


# ========== Pydantic 模型定义 ==========

class WeatherQuery(BaseModel):
    """天气查询参数"""
    city: str = Field(description="城市名称，例如：北京、上海")
    days: int = Field(default=1, ge=1, le=7, description="查询天数，1-7天")


class CalculationInput(BaseModel):
    """计算输入参数"""
    operation: str = Field(description="运算类型：add, subtract, multiply, divide")
    a: float = Field(description="第一个数字")
    b: float = Field(description="第二个数字")


class MovieSearch(BaseModel):
    """电影搜索参数"""
    title: Optional[str] = Field(default=None, description="电影标题")
    genre: Optional[str] = Field(default=None, description="电影类型")
    year: Optional[int] = Field(default=None, description="上映年份")


# ========== 使用 Pydantic 模型的 Tool ==========

@tool(args_schema=WeatherQuery)
def get_weather(query: WeatherQuery) -> str:
    """
    查询指定城市的天气预报
    
    Args:
        query: 天气查询参数，包含城市名称和天数
    
    Returns:
        天气信息字符串
    """
    # 这里模拟天气数据，实际应用中可以调用真实的天气 API
    weather_data = {
        "北京": {
            "temperature": "18°C",
            "condition": "多云",
            "humidity": "65%"
        },
        "上海": {
            "temperature": "22°C",
            "condition": "晴",
            "humidity": "70%"
        },
        "广州": {
            "temperature": "28°C",
            "condition": "雷阵雨",
            "humidity": "85%"
        }
    }
    
    city = query.city
    if city in weather_data:
        data = weather_data[city]
        return f"{city}未来{query.days}天天气预报:\n温度: {data['temperature']}\n天气: {data['condition']}\n湿度: {data['humidity']}"
    else:
        return f"抱歉，暂无 {city} 的天气数据"


# ========== 使用 StructuredTool ==========

def calculate_operation(params: dict) -> str:
    """执行四则运算"""
    operation = params["operation"]
    a = params["a"]
    b = params["b"]
    
    operations = {
        "add": lambda x, y: x + y,
        "subtract": lambda x, y: x - y,
        "multiply": lambda x, y: x * y,
        "divide": lambda x, y: x / y if y != 0 else "除数不能为零"
    }
    
    if operation in operations:
        result = operations[operation](a, b)
        return f"{a} {operation} {b} = {result}"
    else:
        return f"不支持的运算类型: {operation}"


calculator = StructuredTool.from_function(
    func=calculate_operation,
    name="calculator",
    description="执行基本的四则运算：add（加）、subtract（减）、multiply（乘）、divide（除）",
    args_schema=CalculationInput
)


# ========== 异步 Tool ==========

@tool
async def async_get_user_info(user_id: int) -> dict:
    """
    异步获取用户信息
    
    Args:
        user_id: 用户 ID
    
    Returns:
        用户信息字典
    """
    # 模拟异步操作
    await asyncio.sleep(0.5)
    
    # 模拟用户数据
    users = {
        1: {"name": "张三", "age": 28, "city": "北京"},
        2: {"name": "李四", "age": 32, "city": "上海"},
        3: {"name": "王五", "age": 25, "city": "广州"}
    }
    
    return users.get(user_id, {"error": "用户不存在"})


# ========== 工具集合 ==========

class ToolCollection:
    """工具集合管理器"""
    
    def __init__(self):
        self.tools = {}
    
    def add_tool(self, tool_instance):
        """添加工具"""
        self.tools[tool_instance.name] = tool_instance
        print(f"✅ 工具 '{tool_instance.name}' 已添加")
    
    def get_tool(self, name: str):
        """获取工具"""
        return self.tools.get(name)
    
    def list_tools(self):
        """列出所有工具"""
        return list(self.tools.keys())
    
    def get_tool_descriptions(self):
        """获取所有工具的描述"""
        descriptions = {}
        for name, tool in self.tools.items():
            descriptions[name] = tool.description
        return descriptions


# ========== 使用示例 ==========

def example_1_basic_tool():
    """示例 1: 基本工具使用"""
    print("\n" + "="*60)
    print("示例 1: 使用 Pydantic 模型的工具")
    print("="*60)
    
    # 创建查询对象
    query = WeatherQuery(city="北京", days=3)
    
    # 调用工具
    result = get_weather.invoke({"query": query})
    print(result)


def example_2_structured_tool():
    """示例 2: StructuredTool 使用"""
    print("\n" + "="*60)
    print("示例 2: StructuredTool 使用")
    print("="*60)
    
    # 计算示例
    result1 = calculator.invoke({"operation": "add", "a": 10, "b": 20})
    print(result1)
    
    result2 = calculator.invoke({"operation": "multiply", "a": 5, "b": 6})
    print(result2)
    
    result3 = calculator.invoke({"operation": "divide", "a": 100, "b": 4})
    print(result3)


def example_3_tool_collection():
    """示例 3: 工具集合管理"""
    print("\n" + "="*60)
    print("示例 3: 工具集合管理")
    print("="*60)
    
    # 创建工具集合
    collection = ToolCollection()
    
    # 添加工具
    collection.add_tool(get_weather)
    collection.add_tool(calculator)
    
    # 列出所有工具
    print(f"\n可用工具: {collection.list_tools()}")
    
    # 获取工具描述
    print(f"\n工具描述:")
    for name, desc in collection.get_tool_descriptions().items():
        print(f"  - {name}: {desc}")
    
    # 使用工具
    print(f"\n使用计算器:")
    calc_tool = collection.get_tool("calculator")
    result = calc_tool.invoke({"operation": "add", "a": 15, "b": 25})
    print(result)


def example_4_tool_metadata():
    """示例 4: 工具元数据"""
    print("\n" + "="*60)
    print("示例 4: 工具元数据")
    print("="*60)
    
    print(f"工具名称: {get_weather.name}")
    print(f"工具描述: {get_weather.description}")
    print(f"参数模式:")
    schema = get_weather.args_schema.schema()
    print(json.dumps(schema, indent=2, ensure_ascii=False))


def example_5_error_handling():
    """示例 5: 错误处理"""
    print("\n" + "="*60)
    print("示例 5: 错误处理")
    print("="*60)
    
    # 测试除以零
    try:
        result = calculator.invoke({"operation": "divide", "a": 10, "b": 0})
        print(result)
    except Exception as e:
        print(f"❌ 捕获到错误: {e}")
    
    # 测试无效运算
    print("\n测试无效运算类型:")
    result = calculator.invoke({"operation": "power", "a": 2, "b": 3})
    print(result)


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 2: LangChain Tool 体系深入".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_basic_tool()
    example_2_structured_tool()
    example_3_tool_collection()
    example_4_tool_metadata()
    example_5_error_handling()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
