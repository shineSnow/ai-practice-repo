"""
Lesson 7: 异步 Skill 设计
学习目标:
1. 理解异步编程基础
2. 掌握异步 Tool 实现
3. 学习并发控制
4. 实现超时处理
"""

import asyncio
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import time


# ========== 基础异步 Skill ==========

@tool
async def async_add_numbers(a: float, b: float) -> float:
    """
    异步加法计算
    
    Args:
        a: 第一个数字
        b: 第二个数字
    
    Returns:
        两数之和
    """
    # 模拟异步操作
    await asyncio.sleep(0.5)
    return a + b


@tool
async def async_multiply_numbers(a: float, b: float) -> float:
    """异步乘法计算"""
    await asyncio.sleep(0.3)
    return a * b


# ========== 异步 API 调用 Skill ==========

@tool
async def async_get_weather(city: str) -> Dict:
    """
    异步获取天气信息
    
    Args:
        city: 城市名称
    
    Returns:
        天气信息字典
    """
    # 模拟 API 调用延迟
    await asyncio.sleep(1.0)
    
    weather_data = {
        "北京": {"temp": 18, "condition": "多云", "humidity": 65},
        "上海": {"temp": 22, "condition": "晴", "humidity": 70},
        "广州": {"temp": 28, "condition": "雷阵雨", "humidity": 85}
    }
    
    return weather_data.get(city, {"error": "未找到该城市天气信息"})


@tool
async def async_get_stock_price(symbol: str) -> Dict:
    """
    异步获取股票价格
    
    Args:
        symbol: 股票代码
    
    Returns:
        股票信息字典
    """
    await asyncio.sleep(0.8)
    
    stock_data = {
        "AAPL": {"price": 178.50, "change": 2.30, "change_percent": 1.30},
        "GOOGL": {"price": 142.80, "change": -1.20, "change_percent": -0.83},
        "TSLA": {"price": 245.60, "change": 5.40, "change_percent": 2.25}
    }
    
    return stock_data.get(symbol.upper(), {"error": "未找到该股票"})


@tool
async def async_get_news(topic: str, limit: int = 5) -> List[Dict]:
    """
    异步获取新闻
    
    Args:
        topic: 新闻主题
        limit: 返回数量
    
    Returns:
        新闻列表
    """
    await asyncio.sleep(1.2)
    
    news = [
        {"title": f"关于{topic}的新闻1", "source": "新华社", "time": "2024-03-19"},
        {"title": f"关于{topic}的新闻2", "source": "人民日报", "time": "2024-03-18"},
        {"title": f"关于{topic}的新闻3", "source": "央视", "time": "2024-03-17"},
        {"title": f"关于{topic}的新闻4", "source": "科技日报", "time": "2024-03-16"},
        {"title": f"关于{topic}的新闻5", "source": "经济日报", "time": "2024-03-15"}
    ]
    
    return news[:limit]


# ========== 并发控制 ==========

class AsyncConcurrentExecutor:
    """异步并发执行器"""
    
    def __init__(self, max_concurrent: int = 5):
        self.semaphore = asyncio.Semaphore(max_concurrent)
    
    async def execute_with_limit(self, coro):
        """带并发限制执行协程"""
        async with self.semaphore:
            return await coro
    
    async def execute_all(self, tasks: List) -> List:
        """执行所有任务"""
        return await asyncio.gather(*tasks)


# ========== 超时控制 ==========

class TimeoutController:
    """超时控制器"""
    
    @staticmethod
    async def execute_with_timeout(coro, timeout: float):
        """
        带超时执行的协程
        
        Args:
            coro: 协程对象
            timeout: 超时时间（秒）
        
        Returns:
            执行结果或超时错误
        """
        try:
            result = await asyncio.wait_for(coro, timeout=timeout)
            return {"success": True, "result": result}
        except asyncio.TimeoutError:
            return {"success": False, "error": f"操作超时（{timeout}秒）"}
        except Exception as e:
            return {"success": False, "error": str(e)}


# ========== 批量异步 Skill ==========

@tool
async def async_batch_weather(cities: List[str]) -> Dict[str, Dict]:
    """
    批量获取多个城市的天气
    
    Args:
        cities: 城市列表
    
    Returns:
        城市天气字典
    """
    tasks = [async_get_weather.ainvoke({"city": city}) for city in cities]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    weather_dict = {}
    for city, result in zip(cities, results):
        if isinstance(result, Exception):
            weather_dict[city] = {"error": str(result)}
        else:
            weather_dict[city] = result
    
    return weather_dict


# ========== 异步数据聚合 ==========

class AsyncDataAggregator:
    """异步数据聚合器"""
    
    async def collect_travel_info(self, city: str) -> Dict:
        """
        收集旅行相关信息（并发执行）
        
        Args:
            city: 城市名称
        
        Returns:
            汇总信息
        """
        start_time = time.time()
        
        # 并发执行多个异步任务
        tasks = [
            async_get_weather.ainvoke({"city": city}),
            async_get_news.ainvoke({"topic": city, "limit": 3}),
        ]
        
        try:
            weather, news = await asyncio.gather(*tasks, return_exceptions=True)
        except Exception as e:
            return {"error": f"数据收集失败: {str(e)}"}
        
        elapsed = time.time() - start_time
        
        return {
            "city": city,
            "weather": weather if not isinstance(weather, Exception) else {"error": str(weather)},
            "news": news if not isinstance(news, Exception) else [],
            "collection_time": f"{elapsed:.2f}s"
        }


# ========== 异步任务队列 ==========

class AsyncTaskQueue:
    """异步任务队列"""
    
    def __init__(self):
        self.queue = asyncio.Queue()
        self.results = {}
        self.running = False
    
    async def add_task(self, task_id: str, coro):
        """添加任务到队列"""
        await self.queue.put((task_id, coro))
    
    async def worker(self):
        """工作协程"""
        while self.running:
            try:
                task_id, coro = await asyncio.wait_for(
                    self.queue.get(),
                    timeout=1.0
                )
                
                result = await coro
                self.results[task_id] = {
                    "result": result,
                    "timestamp": time.time()
                }
                
                self.queue.task_done()
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.results[task_id] = {"error": str(e)}
    
    async def start(self, num_workers: int = 3):
        """启动队列"""
        self.running = True
        self.workers = [
            asyncio.create_task(self.worker())
            for _ in range(num_workers)
        ]
    
    async def stop(self):
        """停止队列"""
        self.running = False
        await self.queue.join()
        
        for worker in self.workers:
            worker.cancel()
        
        await asyncio.gather(*self.workers, return_exceptions=True)
    
    async def wait_for_result(self, task_id: str, timeout: float = 30.0) -> Optional[Dict]:
        """等待任务结果"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if task_id in self.results:
                return self.results[task_id]
            await asyncio.sleep(0.1)
        
        return None


# ========== 使用示例 ==========

async def example_1_basic_async():
    """示例 1: 基础异步调用"""
    print("\n" + "="*60)
    print("示例 1: 基础异步调用")
    print("="*60)
    
    # 异步加法
    result1 = await async_add_numbers.ainvoke({"a": 10, "b": 20})
    print(f"\n10 + 20 = {result1}")
    
    # 异步乘法
    result2 = await async_multiply_numbers.ainvoke({"a": 5, "b": 6})
    print(f"5 × 6 = {result2}")


async def example_2_async_api_calls():
    """示例 2: 异步 API 调用"""
    print("\n" + "="*60)
    print("示例 2: 异步 API 调用")
    print("="*60)
    
    # 并发调用多个 API
    print("\n并发调用天气、股票和新闻 API...")
    start = time.time()
    
    tasks = [
        async_get_weather.ainvoke({"city": "北京"}),
        async_get_stock_price.ainvoke({"symbol": "AAPL"}),
        async_get_news.ainvoke({"topic": "科技", "limit": 3})
    ]
    
    weather, stock, news = await asyncio.gather(*tasks)
    
    elapsed = time.time() - start
    
    print(f"\n获取完成！耗时: {elapsed:.2f}s")
    print(f"\n天气: {weather}")
    print(f"\n股票: {stock}")
    print(f"\n新闻: {len(news)} 条")


async def example_3_concurrent_control():
    """示例 3: 并发控制"""
    print("\n" + "="*60)
    print("示例 3: 并发控制")
    print("="*60)
    
    executor = AsyncConcurrentExecutor(max_concurrent=3)
    
    # 创建多个任务
    tasks = []
    for i in range(5):
        async def task(i):
            await asyncio.sleep(0.5)
            return f"任务{i}完成"
        
        tasks.append(executor.execute_with_limit(task(i)))
    
    start = time.time()
    results = await executor.execute_all(tasks)
    elapsed = time.time() - start
    
    print(f"\n所有任务完成！耗时: {elapsed:.2f}s")
    for i, result in enumerate(results):
        print(f"  {result}")


async def example_4_timeout_control():
    """示例 4: 超时控制"""
    print("\n" + "="*60)
    print("示例 4: 超时控制")
    print("="*60)
    
    controller = TimeoutController()
    
    # 正常超时
    print("\n测试1: 1秒超时（任务需要0.5秒）")
    result1 = await controller.execute_with_timeout(
        async_get_weather.ainvoke({"city": "北京"}),
        timeout=1.0
    )
    print(f"结果: {result1}")
    
    # 超时错误
    print("\n测试2: 0.3秒超时（任务需要1秒）")
    result2 = await controller.execute_with_timeout(
        async_get_weather.ainvoke({"city": "上海"}),
        timeout=0.3
    )
    print(f"结果: {result2}")


async def example_5_batch_processing():
    """示例 5: 批量处理"""
    print("\n" + "="*60)
    print("示例 5: 批量天气查询")
    print("="*60)
    
    cities = ["北京", "上海", "广州", "深圳", "杭州"]
    
    print(f"\n查询 {len(cities)} 个城市的天气...")
    start = time.time()
    
    result = await async_batch_weather.ainvoke({"cities": cities})
    
    elapsed = time.time() - start
    
    print(f"\n查询完成！耗时: {elapsed:.2f}s")
    for city, weather in result.items():
        print(f"\n{city}:")
        if "error" in weather:
            print(f"  ❌ {weather['error']}")
        else:
            print(f"  温度: {weather['temp']}°C")
            print(f"  天气: {weather['condition']}")


async def example_6_data_aggregation():
    """示例 6: 数据聚合"""
    print("\n" + "="*60)
    print("示例 6: 异步数据聚合")
    print("="*60)
    
    aggregator = AsyncDataAggregator()
    
    cities = ["北京", "上海", "广州"]
    
    for city in cities:
        print(f"\n收集 {city} 的旅行信息...")
        result = await aggregator.collect_travel_info(city)
        
        print(f"收集时间: {result['collection_time']}")
        print(f"天气: {result['weather'].get('temp', 'N/A')}°C")
        print(f"新闻: {len(result['news'])} 条")


async def example_7_task_queue():
    """示例 7: 任务队列"""
    print("\n" + "="*60)
    print("示例 7: 异步任务队列")
    print("="*60)
    
    queue = AsyncTaskQueue()
    
    # 启动队列
    await queue.start(num_workers=2)
    
    # 添加任务
    print("\n添加任务...")
    for i in range(5):
        async def task(i):
            await asyncio.sleep(0.3)
            return f"任务{i}结果"
        
        await queue.add_task(f"task{i}", task(i))
    
    # 等待所有任务完成
    print("等待所有任务完成...")
    await asyncio.sleep(2)
    
    # 检查结果
    print(f"\n已完成任务: {len(queue.results)}")
    for task_id, result in queue.results.items():
        if "error" not in result:
            print(f"  {task_id}: {result['result']}")
        else:
            print(f"  {task_id}: ❌ {result['error']}")
    
    # 停止队列
    await queue.stop()


# ========== 主函数 ==========

async def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 7: 异步 Skill 设计".center(60))
    print("".center(60, "="))
    
    # 运行示例
    await example_1_basic_async()
    await example_2_async_api_calls()
    await example_3_concurrent_control()
    await example_4_timeout_control()
    await example_5_batch_processing()
    await example_6_data_aggregation()
    await example_7_task_queue()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
