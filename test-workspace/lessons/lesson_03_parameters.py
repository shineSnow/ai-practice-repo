"""
Lesson 3: Skill 的参数系统
学习目标:
1. 理解 Pydantic 模型设计
2. 掌握参数验证和类型检查
3. 学习可选参数与默认值
4. 实现复杂参数结构设计
"""

from langchain_core.tools import tool
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Literal, Union
from datetime import datetime, date
from enum import Enum


# ========== 基础参数验证 ==========

class SimpleCalcInput(BaseModel):
    """简单计算输入"""
    a: float = Field(description="第一个数字", gt=-1000, lt=1000)
    b: float = Field(description="第二个数字", gt=-1000, lt=1000)
    operation: Literal["add", "subtract", "multiply", "divide"] = Field(
        description="运算类型"
    )


@tool(args_schema=SimpleCalcInput)
def calculate_with_validation(params: SimpleCalcInput) -> str:
    """带参数验证的计算工具"""
    operations = {
        "add": lambda x, y: x + y,
        "subtract": lambda x, y: x - y,
        "multiply": lambda x, y: x * y,
        "divide": lambda x, y: x / y if y != 0 else None
    }
    
    result = operations[params.operation](params.a, params.b)
    
    if result is None:
        return "除数不能为零"
    
    return f"{params.a} {params.operation} {params.b} = {result}"


# ========== 可选参数与默认值 ==========

class MovieSearchInput(BaseModel):
    """电影搜索输入"""
    title: Optional[str] = Field(default=None, description="电影标题")
    genre: Optional[str] = Field(default=None, description="电影类型")
    year: Optional[int] = Field(default=None, description="上映年份")
    min_rating: float = Field(default=7.0, ge=0, le=10, description="最低评分")
    limit: int = Field(default=10, ge=1, le=100, description="返回结果数量")


@tool(args_schema=MovieSearchInput)
def search_movies(params: MovieSearchInput) -> str:
    """搜索电影"""
    # 模拟电影数据库
    movies = [
        {"title": "肖申克的救赎", "genre": "剧情", "year": 1994, "rating": 9.7},
        {"title": "霸王别姬", "genre": "剧情", "year": 1993, "rating": 9.6},
        {"title": "阿甘正传", "genre": "剧情", "year": 1994, "rating": 9.5},
        {"title": "盗梦空间", "genre": "科幻", "year": 2010, "rating": 9.3},
        {"title": "星际穿越", "genre": "科幻", "year": 2014, "rating": 9.4},
        {"title": "千与千寻", "genre": "动画", "year": 2001, "rating": 9.4},
        {"title": "泰坦尼克号", "genre": "爱情", "year": 1997, "rating": 9.4},
        {"title": "楚门的世界", "genre": "科幻", "year": 1998, "rating": 9.3},
    ]
    
    # 筛选电影
    filtered = movies
    
    if params.title:
        filtered = [m for m in filtered if params.title in m["title"]]
    
    if params.genre:
        filtered = [m for m in filtered if m["genre"] == params.genre]
    
    if params.year:
        filtered = [m for m in filtered if m["year"] == params.year]
    
    filtered = [m for m in filtered if m["rating"] >= params.min_rating]
    
    # 限制结果数量
    results = filtered[:params.limit]
    
    if not results:
        return "未找到符合条件的电影"
    
    output = f"找到 {len(results)} 部电影:\n"
    for i, movie in enumerate(results, 1):
        output += f"\n{i}. {movie['title']} ({movie['year']})\n"
        output += f"   类型: {movie['genre']}, 评分: {movie['rating']}\n"
    
    return output


# ========== 复杂参数结构 ==========

class FlightPreferences(BaseModel):
    """航班偏好"""
    class_type: Literal["economy", "business", "first"] = Field(
        default="economy",
        description="舱位等级"
    )
    direct_flight: bool = Field(default=True, description="是否直飞")
    max_stops: int = Field(default=1, ge=0, le=3, description="最大中转次数")


class FlightSearchInput(BaseModel):
    """航班搜索输入"""
    origin: str = Field(description="出发城市")
    destination: str = Field(description="目的城市")
    departure_date: date = Field(description="出发日期")
    return_date: Optional[date] = Field(default=None, description="返程日期")
    passengers: int = Field(default=1, ge=1, le=9, description="乘客人数")
    preferences: Optional[FlightPreferences] = Field(default=None, description="航班偏好")


@tool(args_schema=FlightSearchInput)
def search_flights(params: FlightSearchInput) -> str:
    """搜索航班"""
    # 模拟航班数据
    flights = [
        {
            "airline": "中国国航",
            "flight_number": "CA1234",
            "departure": "08:00",
            "arrival": "10:30",
            "duration": "2h30m",
            "price": 1200,
            "class": "economy",
            "stops": 0
        },
        {
            "airline": "东方航空",
            "flight_number": "MU5678",
            "departure": "14:00",
            "arrival": "17:15",
            "duration": "3h15m",
            "price": 980,
            "class": "economy",
            "stops": 1
        },
        {
            "airline": "南方航空",
            "flight_number": "CZ9012",
            "departure": "20:00",
            "arrival": "22:45",
            "duration": "2h45m",
            "price": 1350,
            "class": "economy",
            "stops": 0
        }
    ]
    
    output = f"从 {params.origin} 到 {params.destination}\n"
    output += f"出发日期: {params.departure_date}\n"
    if params.return_date:
        output += f"返程日期: {params.return_date}\n"
    output += f"乘客人数: {params.passengers}\n\n"
    
    output += "找到以下航班:\n"
    output += "-" * 60 + "\n"
    
    for i, flight in enumerate(flights, 1):
        output += f"\n{i}. {flight['airline']} {flight['flight_number']}\n"
        output += f"   出发: {flight['departure']} | 到达: {flight['arrival']}\n"
        output += f"   飞行时间: {flight['duration']} | 价格: ¥{flight['price']}\n"
        output += f"   舱位: {flight['class']} | 中转: {flight['stops']}次\n"
    
    return output


# ========== 自定义验证器 ==========

class UserRegistrationInput(BaseModel):
    """用户注册输入"""
    username: str = Field(min_length=3, max_length=20, description="用户名")
    email: str = Field(description="邮箱地址")
    age: int = Field(ge=18, le=120, description="年龄")
    password: str = Field(min_length=8, description="密码")
    
    @validator('email')
    def validate_email(cls, v):
        """验证邮箱格式"""
        if '@' not in v or '.' not in v.split('@')[-1]:
            raise ValueError('邮箱格式不正确')
        return v
    
    @validator('password')
    def validate_password(cls, v):
        """验证密码强度"""
        if not any(c.isdigit() for c in v):
            raise ValueError('密码必须包含数字')
        if not any(c.isupper() for c in v):
            raise ValueError('密码必须包含大写字母')
        if not any(c.islower() for c in v):
            raise ValueError('密码必须包含小写字母')
        return v


@tool(args_schema=UserRegistrationInput)
def register_user(params: UserRegistrationInput) -> str:
    """用户注册"""
    return f"✅ 注册成功！\n\n用户名: {params.username}\n邮箱: {params.email}\n年龄: {params.age}"


# ========== 枚举类型参数 ==========

class OrderStatus(str, Enum):
    """订单状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class OrderQueryInput(BaseModel):
    """订单查询输入"""
    order_id: str = Field(description="订单ID")
    status_filter: Optional[OrderStatus] = Field(default=None, description="状态筛选")
    date_from: Optional[date] = Field(default=None, description="起始日期")
    date_to: Optional[date] = Field(default=None, description="结束日期")


@tool(args_schema=OrderQueryInput)
def query_order(params: OrderQueryInput) -> str:
    """查询订单"""
    orders = [
        {
            "order_id": "ORD-001",
            "status": "delivered",
            "date": "2024-01-15",
            "amount": 299.99
        },
        {
            "order_id": "ORD-002",
            "status": "processing",
            "date": "2024-03-18",
            "amount": 159.50
        },
        {
            "order_id": "ORD-003",
            "status": "shipped",
            "date": "2024-03-10",
            "amount": 89.00
        }
    ]
    
    filtered = [o for o in orders if o["order_id"] == params.order_id]
    
    if not filtered:
        return f"未找到订单 {params.order_id}"
    
    order = filtered[0]
    output = f"订单详情:\n"
    output += f"订单号: {order['order_id']}\n"
    output += f"状态: {order['status']}\n"
    output += f"日期: {order['date']}\n"
    output += f"金额: ¥{order['amount']}\n"
    
    return output


# ========== 使用示例 ==========

def example_1_basic_validation():
    """示例 1: 基础参数验证"""
    print("\n" + "="*60)
    print("示例 1: 基础参数验证")
    print("="*60)
    
    input_data = SimpleCalcInput(a=10, b=5, operation="add")
    result = calculate_with_validation.invoke({"params": input_data})
    print(result)


def example_2_optional_params():
    """示例 2: 可选参数使用"""
    print("\n" + "="*60)
    print("示例 2: 可选参数使用")
    print("="*60)
    
    # 只使用必需参数
    print("\n使用默认参数（最低评分 7.0，限制 10 个结果）:")
    input_data = MovieSearchInput(genre="科幻")
    result = search_movies.invoke({"params": input_data})
    print(result)
    
    # 使用自定义参数
    print("\n" + "="*60)
    print("\n使用自定义参数（最低评分 9.3，限制 3 个结果）:")
    input_data = MovieSearchInput(genre="科幻", min_rating=9.3, limit=3)
    result = search_movies.invoke({"params": input_data})
    print(result)


def example_3_complex_structure():
    """示例 3: 复杂参数结构"""
    print("\n" + "="*60)
    print("示例 3: 复杂参数结构")
    print("="*60)
    
    preferences = FlightPreferences(class_type="economy", direct_flight=True)
    input_data = FlightSearchInput(
        origin="北京",
        destination="上海",
        departure_date=date(2024, 4, 1),
        return_date=date(2024, 4, 5),
        passengers=2,
        preferences=preferences
    )
    result = search_flights.invoke({"params": input_data})
    print(result)


def example_4_custom_validation():
    """示例 4: 自定义验证器"""
    print("\n" + "="*60)
    print("示例 4: 自定义验证器")
    print("="*60)
    
    # 正确的数据
    print("\n正确的注册信息:")
    input_data = UserRegistrationInput(
        username="user123",
        email="test@example.com",
        age=25,
        password="Secure123"
    )
    result = register_user.invoke({"params": input_data})
    print(result)
    
    # 错误的邮箱格式
    print("\n" + "="*60)
    print("\n错误的邮箱格式:")
    try:
        UserRegistrationInput(
            username="user123",
            email="invalid-email",
            age=25,
            password="Secure123"
        )
    except Exception as e:
        print(f"❌ 验证错误: {e}")
    
    # 弱密码
    print("\n弱密码（缺少数字）:")
    try:
        UserRegistrationInput(
            username="user123",
            email="test@example.com",
            age=25,
            password="SecurePass"
        )
    except Exception as e:
        print(f"❌ 验证错误: {e}")


def example_5_enum_type():
    """示例 5: 枚举类型"""
    print("\n" + "="*60)
    print("示例 5: 枚举类型")
    print("="*60)
    
    input_data = OrderQueryInput(order_id="ORD-001")
    result = query_order.invoke({"params": input_data})
    print(result)


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 3: Skill 的参数系统".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_basic_validation()
    example_2_optional_params()
    example_3_complex_structure()
    example_4_custom_validation()
    example_5_enum_type()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
