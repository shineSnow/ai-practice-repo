"""
Lesson 1: 创建第一个 Skill
学习目标:
1. 理解 Skill 的基本概念
2. 创建简单的计算 Skill
3. 使用 LangChain 的 Tool 装饰器
4. 手动调用 Skill
"""

from langchain_core.tools import tool
from typing import Optional
import math


# ========== 基础 Skill 示例 ==========

@tool
def add_numbers(a: float, b: float) -> float:
    """
    将两个数字相加
    
    Args:
        a: 第一个数字
        b: 第二个数字
    
    Returns:
        两个数字的和
    """
    return a + b


@tool
def multiply_numbers(a: float, b: float) -> float:
    """
    将两个数字相乘
    
    Args:
        a: 第一个数字
        b: 第二个数字
    
    Returns:
        两个数字的乘积
    """
    return a * b


@tool
def calculate_circle_area(radius: float) -> float:
    """
    计算圆的面积
    
    Args:
        radius: 圆的半径
    
    Returns:
        圆的面积
    
    Raises:
        ValueError: 当半径为负数时
    """
    if radius < 0:
        raise ValueError("半径不能为负数")
    return math.pi * radius ** 2


@tool
def calculate_circle_circumference(radius: float) -> float:
    """
    计算圆的周长
    
    Args:
        radius: 圆的半径
    
    Returns:
        圆的周长
    """
    if radius < 0:
        raise ValueError("半径不能为负数")
    return 2 * math.pi * radius


# ========== 带可选参数的 Skill ==========

@tool
def power(base: float, exponent: float = 2.0) -> float:
    """
    计算数字的幂
    
    Args:
        base: 底数
        exponent: 指数，默认为 2（平方）
    
    Returns:
        计算结果
    """
    return base ** exponent


# ========== 复杂输入的 Skill ==========

@tool
def calculate_rectangle_area(length: float, width: float) -> dict:
    """
    计算矩形的面积并返回详细信息
    
    Args:
        length: 长度
        width: 宽度
    
    Returns:
        包含面积、周长和对角线长度的字典
    """
    area = length * width
    perimeter = 2 * (length + width)
    diagonal = math.sqrt(length ** 2 + width ** 2)
    
    return {
        "area": area,
        "perimeter": perimeter,
        "diagonal": diagonal,
        "dimensions": {
            "length": length,
            "width": width
        }
    }


# ========== Skill 注册和管理 ==========

class SkillRegistry:
    """Skill 注册表"""
    
    def __init__(self):
        self.skills = {}
    
    def register(self, name: str, skill):
        """注册 Skill"""
        self.skills[name] = skill
        print(f"✅ Skill '{name}' 已注册")
    
    def get(self, name: str):
        """获取 Skill"""
        return self.skills.get(name)
    
    def list_all(self):
        """列出所有 Skill"""
        return list(self.skills.keys())
    
    def call(self, name: str, **kwargs):
        """调用 Skill"""
        skill = self.get(name)
        if skill:
            return skill.invoke(kwargs)
        else:
            raise ValueError(f"Skill '{name}' 不存在")


# ========== 使用示例 ==========

def example_1_basic_usage():
    """示例 1: 基本 Skill 使用"""
    print("\n" + "="*60)
    print("示例 1: 基本数学计算 Skill")
    print("="*60)
    
    # 直接调用 Skill
    result = add_numbers.invoke({"a": 5, "b": 3})
    print(f"5 + 3 = {result}")
    
    result = multiply_numbers.invoke({"a": 4, "b": 7})
    print(f"4 × 7 = {result}")
    
    result = calculate_circle_area.invoke({"radius": 5})
    print(f"半径为 5 的圆面积 = {result:.2f}")


def example_2_optional_params():
    """示例 2: 带可选参数的 Skill"""
    print("\n" + "="*60)
    print("示例 2: 带可选参数的 Skill")
    print("="*60)
    
    # 使用默认参数
    result1 = power.invoke({"base": 5})
    print(f"5 的平方 = {result1}")
    
    # 指定指数
    result2 = power.invoke({"base": 2, "exponent": 10})
    print(f"2 的 10 次方 = {result2}")


def example_3_complex_output():
    """示例 3: 复杂输出格式"""
    print("\n" + "="*60)
    print("示例 3: 复杂输出格式的 Skill")
    print("="*60)
    
    result = calculate_rectangle_area.invoke({"length": 6, "width": 4})
    print(f"\n矩形信息 (6 × 4):")
    print(f"  面积: {result['area']}")
    print(f"  周长: {result['perimeter']}")
    print(f"  对角线: {result['diagonal']:.2f}")


def example_4_skill_registry():
    """示例 4: 使用 Skill 注册表"""
    print("\n" + "="*60)
    print("示例 4: Skill 注册表管理")
    print("="*60)
    
    # 创建注册表
    registry = SkillRegistry()
    
    # 注册 Skills
    registry.register("add", add_numbers)
    registry.register("multiply", multiply_numbers)
    registry.register("circle_area", calculate_circle_area)
    
    # 列出所有 Skills
    print(f"\n已注册的 Skills: {registry.list_all()}")
    
    # 通过注册表调用
    result1 = registry.call("add", a=10, b=20)
    print(f"\n通过注册表调用 add: 10 + 20 = {result1}")
    
    result2 = registry.call("circle_area", radius=3)
    print(f"通过注册表调用 circle_area (半径=3): {result2:.2f}")


def example_5_error_handling():
    """示例 5: 错误处理"""
    print("\n" + "="*60)
    print("示例 5: Skill 错误处理")
    print("="*60)
    
    try:
        # 尝试用负半径计算圆面积
        result = calculate_circle_area.invoke({"radius": -5})
    except Exception as e:
        print(f"❌ 捕获到错误: {e}")
    
    print("\n使用正确的参数重新计算...")
    result = calculate_circle_area.invoke({"radius": 5})
    print(f"✅ 半径为 5 的圆面积 = {result:.2f}")


def example_6_skill_metadata():
    """示例 6: 访问 Skill 元数据"""
    print("\n" + "="*60)
    print("示例 6: Skill 元数据")
    print("="*60)
    
    # 访问 Skill 的名称
    print(f"Skill 名称: {add_numbers.name}")
    
    # 访问 Skill 的描述
    print(f"Skill 描述: {add_numbers.description}")
    
    # 访问 Skill 的参数信息
    print(f"参数定义: {add_numbers.args_schema.schema()}")


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 1: 创建第一个 Skill".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_basic_usage()
    example_2_optional_params()
    example_3_complex_output()
    example_4_skill_registry()
    example_5_error_handling()
    example_6_skill_metadata()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
