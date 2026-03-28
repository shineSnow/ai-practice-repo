"""
Lesson 8: Skill 的工具集成
学习目标:
1. 掌握外部 API 集成
2. 学习数据库交互
3. 实现文件系统操作
4. 集成第三方服务
"""

import hashlib
import json
import os
from datetime import datetime
from typing import Dict, Any

from langchain_core.tools import tool


# ========== API 集成 Skill ==========

class WeatherAPISkill:
    """天气 API 集成"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("WEATHER_API_KEY")
        self.mock_data = {
            "北京": {"temp": 18, "condition": "多云", "humidity": 65},
            "上海": {"temp": 22, "condition": "晴", "humidity": 70},
            "广州": {"temp": 28, "condition": "雷阵雨", "humidity": 85},
            "深圳": {"temp": 26, "condition": "多云", "humidity": 80},
            "杭州": {"temp": 20, "condition": "小雨", "humidity": 75}
        }
    
    @tool
    def get_weather(self, city: str) -> str:
        """
        获取城市天气信息
        
        Args:
            city: 城市名称
        
        Returns:
            天气信息字符串
        """
        # 在实际应用中，这里会调用真实的 API
        # response = requests.get(f"http://api.weather.com/v1/current?city={city}&key={self.api_key}")
        
        if city in self.mock_data:
            data = self.mock_data[city]
            return f"{city} 当前天气：\n温度: {data['temp']}°C\n天气: {data['condition']}\n湿度: {data['humidity']}%"
        else:
            return f"抱歉，暂无 {city} 的天气数据"


class FinanceAPISkill:
    """金融 API 集成"""
    
    @tool
    def get_stock_price(self, symbol: str) -> Dict:
        """
        获取股票实时价格
        
        Args:
            symbol: 股票代码
        
        Returns:
            股票信息字典
        """
        # 模拟数据
        stock_data = {
            "AAPL": {"price": 178.50, "change": 2.30, "change_percent": 1.30},
            "GOOGL": {"price": 142.80, "change": -1.20, "change_percent": -0.83},
            "TSLA": {"price": 245.60, "change": 5.40, "change_percent": 2.25},
            "MSFT": {"price": 378.90, "change": 3.15, "change_percent": 0.84},
            "AMZN": {"price": 178.25, "change": -2.45, "change_percent": -1.35}
        }
        
        return stock_data.get(symbol.upper(), {"error": "未找到该股票"})


# ========== 数据库交互 Skill（模拟）==========

class DatabaseSkill:
    """数据库操作 Skill（使用内存字典模拟）"""
    
    def __init__(self):
        self.users = {}
        self.products = {}
        self.orders = {}
    
    @tool
    def create_user(self, name: str, email: str, age: int) -> str:
        """
        创建用户
        
        Args:
            name: 用户名
            email: 邮箱
            age: 年龄
        
        Returns:
            用户 ID
        """
        user_id = hashlib.md5(f"{name}{email}{datetime.now()}".encode()).hexdigest()[:8]
        user_data = {
            "id": user_id,
            "name": name,
            "email": email,
            "age": age,
            "created_at": datetime.now().isoformat()
        }
        self.users[user_id] = user_data
        return f"✅ 用户创建成功！ID: {user_id}"
    
    @tool
    def get_user(self, user_id: str) -> str:
        """
        获取用户信息
        
        Args:
            user_id: 用户 ID
        
        Returns:
            用户信息
        """
        if user_id in self.users:
            user = self.users[user_id]
            return json.dumps(user, ensure_ascii=False, indent=2)
        return f"❌ 用户 {user_id} 不存在"
    
    @tool
    def update_user(self, user_id: str, **kwargs) -> str:
        """
        更新用户信息
        
        Args:
            user_id: 用户 ID
            **kwargs: 要更新的字段
        
        Returns:
            更新结果
        """
        if user_id in self.users:
            self.users[user_id].update(kwargs)
            self.users[user_id]["updated_at"] = datetime.now().isoformat()
            return f"✅ 用户 {user_id} 更新成功"
        return f"❌ 用户 {user_id} 不存在"
    
    @tool
    def list_users(self, min_age: int = None, max_age: int = None) -> str:
        """
        列出所有用户
        
        Args:
            min_age: 最小年龄
            max_age: 最大年龄
        
        Returns:
            用户列表
        """
        users = list(self.users.values())
        
        if min_age:
            users = [u for u in users if u.get("age", 0) >= min_age]
        if max_age:
            users = [u for u in users if u.get("age", 0) <= max_age]
        
        if not users:
            return "没有符合条件的用户"
        
        output = "用户列表:\n"
        for user in users:
            output += f"\nID: {user['id']} | 姓名: {user['name']} | 邮箱: {user['email']} | 年龄: {user['age']}"
        
        return output


# ========== 文件系统操作 Skill ==========

class FileSystemSkill:
    """文件系统操作 Skill"""
    
    def __init__(self, base_dir: str = "./data"):
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)
    
    @tool
    def write_file(self, filename: str, content: str) -> str:
        """
        写入文件
        
        Args:
            filename: 文件名
            content: 文件内容
        
        Returns:
            操作结果
        """
        filepath = os.path.join(self.base_dir, filename)
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"✅ 文件 {filename} 写入成功"
        except Exception as e:
            return f"❌ 写入文件失败: {str(e)}"
    
    @tool
    def read_file(self, filename: str) -> str:
        """
        读取文件
        
        Args:
            filename: 文件名
        
        Returns:
            文件内容
        """
        filepath = os.path.join(self.base_dir, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            return f"文件内容:\n{content}"
        except FileNotFoundError:
            return f"❌ 文件 {filename} 不存在"
        except Exception as e:
            return f"❌ 读取文件失败: {str(e)}"
    
    @tool
    def list_files(self, extension: str = None) -> str:
        """
        列出文件
        
        Args:
            extension: 文件扩展名过滤
        
        Returns:
            文件列表
        """
        try:
            files = os.listdir(self.base_dir)
            
            if extension:
                files = [f for f in files if f.endswith(extension)]
            
            if not files:
                return "没有找到文件"
            
            output = "文件列表:\n"
            for f in files:
                filepath = os.path.join(self.base_dir, f)
                size = os.path.getsize(filepath)
                output += f"\n- {f} ({size} bytes)"
            
            return output
        except Exception as e:
            return f"❌ 列出文件失败: {str(e)}"
    
    @tool
    def delete_file(self, filename: str) -> str:
        """
        删除文件
        
        Args:
            filename: 文件名
        
        Returns:
            操作结果
        """
        filepath = os.path.join(self.base_dir, filename)
        try:
            os.remove(filepath)
            return f"✅ 文件 {filename} 删除成功"
        except FileNotFoundError:
            return f"❌ 文件 {filename} 不存在"
        except Exception as e:
            return f"❌ 删除文件失败: {str(e)}"


# ========== 缓存 Skill ==========

class CacheSkill:
    """缓存操作 Skill"""
    
    def __init__(self):
        self.cache = {}
        self.stats = {"hits": 0, "misses": 0}
    
    @tool
    def set_cache(self, key: str, value: Any, ttl: int = None) -> str:
        """
        设置缓存
        
        Args:
            key: 键
            value: 值
            ttl: 过期时间（秒）
        
        Returns:
            操作结果
        """
        expiry = None
        if ttl:
            expiry = datetime.now().timestamp() + ttl
        
        self.cache[key] = {
            "value": value,
            "expiry": expiry
        }
        return f"✅ 缓存 {key} 设置成功"
    
    @tool
    def get_cache(self, key: str) -> str:
        """
        获取缓存
        
        Args:
            key: 键
        
        Returns:
            缓存值
        """
        if key not in self.cache:
            self.stats["misses"] += 1
            return f"❌ 缓存 {key} 不存在"
        
        item = self.cache[key]
        
        # 检查是否过期
        if item["expiry"] and datetime.now().timestamp() > item["expiry"]:
            del self.cache[key]
            self.stats["misses"] += 1
            return f"❌ 缓存 {key} 已过期"
        
        self.stats["hits"] += 1
        return f"缓存值: {item['value']}"
    
    @tool
    def delete_cache(self, key: str) -> str:
        """
        删除缓存
        
        Args:
            key: 键
        
        Returns:
            操作结果
        """
        if key in self.cache:
            del self.cache[key]
            return f"✅ 缓存 {key} 删除成功"
        return f"❌ 缓存 {key} 不存在"
    
    @tool
    def clear_cache(self) -> str:
        """
        清空所有缓存
        
        Returns:
            操作结果
        """
        count = len(self.cache)
        self.cache.clear()
        return f"✅ 已清空 {count} 个缓存项"
    
    @tool
    def get_stats(self) -> str:
        """
        获取缓存统计
        
        Returns:
            统计信息
        """
        total = self.stats["hits"] + self.stats["misses"]
        hit_rate = (self.stats["hits"] / total * 100) if total > 0 else 0
        
        return f"""
缓存统计:
- 命中次数: {self.stats['hits']}
- 未命中次数: {self.stats['misses']}
- 命中率: {hit_rate:.2f}%
- 当前缓存项: {len(self.cache)}
"""


# ========== 集成示例 ==========

def example_1_api_integration():
    """示例 1: API 集成"""
    print("\n" + "="*60)
    print("示例 1: 外部 API 集成")
    print("="*60)
    
    weather = WeatherAPISkill()
    finance = FinanceAPISkill()
    
    # 天气 API
    print("\n调用天气 API:")
    result = weather.get_weather.invoke({"city": "北京"})
    print(result)
    
    # 股票 API
    print("\n调用股票 API:")
    result = finance.get_stock_price.invoke({"symbol": "AAPL"})
    print(json.dumps(result, ensure_ascii=False, indent=2))


def example_2_database_operations():
    """示例 2: 数据库操作"""
    print("\n" + "="*60)
    print("示例 2: 数据库操作")
    print("="*60)
    
    db = DatabaseSkill()
    
    # 创建用户
    print("\n创建用户:")
    print(db.create_user.invoke({"name": "张三", "email": "zhangsan@example.com", "age": 28}))
    print(db.create_user.invoke({"name": "李四", "email": "lisi@example.com", "age": 32}))
    print(db.create_user.invoke({"name": "王五", "email": "wangwu@example.com", "age": 25}))
    
    # 获取用户
    print("\n" + "-"*60)
    print("\n获取用户:")
    users = list(db.users.keys())
    if users:
        print(db.get_user.invoke({"user_id": users[0]}))
    
    # 更新用户
    print("\n" + "-"*60)
    print("\n更新用户:")
    print(db.update_user.invoke({"user_id": users[0], "age": 29}))
    
    # 列出用户
    print("\n" + "-"*60)
    print("\n列出所有用户:")
    print(db.list_users.invoke({}))
    
    print("\n列出 25-30 岁的用户:")
    print(db.list_users.invoke({"min_age": 25, "max_age": 30}))


def example_3_file_operations():
    """示例 3: 文件操作"""
    print("\n" + "="*60)
    print("示例 3: 文件系统操作")
    print("="*60)
    
    fs = FileSystemSkill("./data")
    
    # 写入文件
    print("\n写入文件:")
    print(fs.write_file.invoke({
        "filename": "test.txt",
        "content": "这是一个测试文件\n第二行内容\n第三行内容"
    }))
    
    print(fs.write_file.invoke({
        "filename": "data.json",
        "content": json.dumps({"key": "value", "number": 123}, ensure_ascii=False)
    }))
    
    # 读取文件
    print("\n" + "-"*60)
    print("\n读取文件:")
    print(fs.read_file.invoke({"filename": "test.txt"}))
    
    # 列出文件
    print("\n" + "-"*60)
    print("\n列出所有文件:")
    print(fs.list_files.invoke({}))
    
    print("\n列出 JSON 文件:")
    print(fs.list_files.invoke({"extension": ".json"}))
    
    # 删除文件
    print("\n" + "-"*60)
    print("\n删除文件:")
    print(fs.delete_file.invoke({"filename": "test.txt"}))


def example_4_cache_operations():
    """示例 4: 缓存操作"""
    print("\n" + "="*60)
    print("示例 4: 缓存操作")
    print("="*60)
    
    cache = CacheSkill()
    
    # 设置缓存
    print("\n设置缓存:")
    print(cache.set_cache.invoke({"key": "user:123", "value": "张三"}))
    print(cache.set_cache.invoke({"key": "user:456", "value": "李四"}))
    print(cache.set_cache.invoke({"key": "temp:data", "value": "临时数据", "ttl": 5}))
    
    # 获取缓存
    print("\n" + "-"*60)
    print("\n获取缓存:")
    print(cache.get_cache.invoke({"key": "user:123"}))
    print(cache.get_cache.invoke({"key": "user:789"}))
    
    # 获取统计
    print("\n" + "-"*60)
    print("\n缓存统计:")
    print(cache.get_stats.invoke({}))
    
    # 删除缓存
    print("\n" + "-"*60)
    print("\n删除缓存:")
    print(cache.delete_cache.invoke({"key": "user:123"}))
    
    # 清空缓存
    print("\n" + "-"*60)
    print("\n清空所有缓存:")
    print(cache.clear_cache.invoke({}))


def example_5_integrated_workflow():
    """示例 5: 集成工作流"""
    print("\n" + "="*60)
    print("示例 5: 集成工作流 - 完整数据处理流程")
    print("="*60)
    
    cache = CacheSkill()
    db = DatabaseSkill()
    fs = FileSystemSkill()
    weather = WeatherAPISkill()
    
    # 1. 创建用户
    print("\n1. 创建用户:")
    user_result = db.create_user.invoke({"name": "旅行者", "email": "travel@example.com", "age": 30})
    print(user_result)
    
    # 2. 缓存用户信息
    print("\n2. 缓存用户信息:")
    print(cache.set_cache.invoke({"key": "user:travel", "value": user_result}))
    
    # 3. 获取天气信息
    print("\n3. 获取旅行目的地天气:")
    weather_result = weather.get_weather.invoke({"city": "北京"})
    print(weather_result)
    
    # 4. 保存天气信息到文件
    print("\n4. 保存天气信息到文件:")
    filename = f"weather_{datetime.now().strftime('%Y%m%d')}.txt"
    print(fs.write_file.invoke({"filename": filename, "content": weather_result}))
    
    # 5. 查看统计
    print("\n5. 缓存统计:")
    print(cache.get_stats.invoke({}))
    
    print("\n✅ 集成工作流完成！")


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 8: Skill 的工具集成".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_api_integration()
    example_2_database_operations()
    example_3_file_operations()
    example_4_cache_operations()
    example_5_integrated_workflow()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
