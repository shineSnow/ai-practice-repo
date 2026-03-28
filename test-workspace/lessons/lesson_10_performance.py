"""
Lesson 10: Skill 的性能优化
学习目标:
1. 掌握缓存策略
2. 学习批量处理优化
3. 实现懒加载设计
4. 优化资源管理
"""

from langchain_core.tools import tool
from langchain_core.pydantic_v1 import BaseModel, Field
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime, timedelta
from functools import wraps
import time
import hashlib
import threading


# ========== 缓存策略 ==========

class CacheEntry:
    """缓存条目"""
    def __init__(self, value: Any, ttl: Optional[float] = None):
        self.value = value
        self.created_at = time.time()
        self.ttl = ttl
        self.hits = 0
    
    def is_expired(self) -> bool:
        """是否过期"""
        if self.ttl is None:
            return False
        return time.time() - self.created_at > self.ttl
    
    def hit(self):
        """记录命中"""
        self.hits += 1


class LRUCache:
    """LRU 缓存"""
    
    def __init__(self, max_size: int = 100):
        self.max_size = max_size
        self.cache: Dict[str, CacheEntry] = {}
        self.access_order: List[str] = []
        self.lock = threading.Lock()
        self.stats = {"hits": 0, "misses": 0, "evictions": 0}
    
    def _update_access(self, key: str):
        """更新访问顺序"""
        if key in self.access_order:
            self.access_order.remove(key)
        self.access_order.append(key)
    
    def _evict(self):
        """淘汰最久未使用的条目"""
        if self.access_order:
            oldest_key = self.access_order.pop(0)
            del self.cache[oldest_key]
            self.stats["evictions"] += 1
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        with self.lock:
            if key in self.cache:
                entry = self.cache[key]
                if entry.is_expired():
                    del self.cache[key]
                    if key in self.access_order:
                        self.access_order.remove(key)
                    self.stats["misses"] += 1
                    return None
                
                entry.hit()
                self._update_access(key)
                self.stats["hits"] += 1
                return entry.value
            
            self.stats["misses"] += 1
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[float] = None):
        """设置缓存"""
        with self.lock:
            # 如果缓存已满，淘汰最久未使用的
            if len(self.cache) >= self.max_size and key not in self.cache:
                self._evict()
            
            self.cache[key] = CacheEntry(value, ttl)
            self._update_access(key)
    
    def clear(self):
        """清空缓存"""
        with self.lock:
            self.cache.clear()
            self.access_order.clear()
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        with self.lock:
            total = self.stats["hits"] + self.stats["misses"]
            hit_rate = (self.stats["hits"] / total * 100) if total > 0 else 0
            
            return {
                **self.stats,
                "size": len(self.cache),
                "max_size": self.max_size,
                "hit_rate": hit_rate
            }


def cached(ttl: Optional[float] = None, max_size: int = 100):
    """缓存装饰器"""
    cache = LRUCache(max_size=max_size)
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            key_parts = [func.__name__] + [str(arg) for arg in args] + [f"{k}={v}" for k, v in sorted(kwargs.items())]
            key = hashlib.md5("|".join(key_parts).encode()).hexdigest()
            
            # 尝试从缓存获取
            result = cache.get(key)
            if result is not None:
                return result
            
            # 执行函数并缓存结果
            result = func(*args, **kwargs)
            cache.set(key, result, ttl)
            
            return result
        
        # 添加缓存控制方法
        wrapper.cache = cache
        wrapper.cache_clear = cache.clear
        wrapper.cache_stats = cache.get_stats
        
        return wrapper
    return decorator


# ========== 批量处理优化 ==========

class BatchProcessor:
    """批量处理器"""
    
    def __init__(self, batch_size: int = 10, timeout: float = 5.0):
        self.batch_size = batch_size
        self.timeout = timeout
        self.buffer = []
        self.lock = threading.Lock()
    
    def add(self, item: Any) -> Optional[List[Any]]:
        """添加项目到批处理缓冲区"""
        with self.lock:
            self.buffer.append(item)
            
            if len(self.buffer) >= self.batch_size:
                batch = self.buffer.copy()
                self.buffer.clear()
                return batch
        
        return None
    
    def flush(self) -> List[Any]:
        """刷新缓冲区"""
        with self.lock:
            batch = self.buffer.copy()
            self.buffer.clear()
            return batch
    
    def get_size(self) -> int:
        """获取缓冲区大小"""
        with self.lock:
            return len(self.buffer)


# ========== 懒加载设计 ==========

class LazyLoader:
    """懒加载器"""
    
    def __init__(self, load_func: Callable, *args, **kwargs):
        self.load_func = load_func
        self.args = args
        self.kwargs = kwargs
        self._loaded = False
        self._value = None
    
    def load(self):
        """加载数据"""
        if not self._loaded:
            self._value = self.load_func(*self.args, **self.kwargs)
            self._loaded = True
        return self._value
    
    @property
    def is_loaded(self) -> bool:
        """是否已加载"""
        return self._loaded
    
    @property
    def value(self) -> Any:
        """获取值（自动加载）"""
        return self.load()


# ========== 资源池管理 ==========

class ResourcePool:
    """资源池"""
    
    def __init__(self, factory: Callable, max_size: int = 10):
        self.factory = factory
        self.max_size = max_size
        self.available = []
        self.in_use = []
        self.lock = threading.Lock()
    
    def acquire(self) -> Any:
        """获取资源"""
        with self.lock:
            if self.available:
                resource = self.available.pop()
                self.in_use.append(resource)
                return resource
            
            if len(self.in_use) < self.max_size:
                resource = self.factory()
                self.in_use.append(resource)
                return resource
            
            raise Exception("资源池已耗尽")
    
    def release(self, resource: Any):
        """释放资源"""
        with self.lock:
            if resource in self.in_use:
                self.in_use.remove(resource)
                self.available.append(resource)
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        with self.lock:
            return {
                "total": len(self.available) + len(self.in_use),
                "available": len(self.available),
                "in_use": len(self.in_use),
                "max_size": self.max_size
            }


# ========== 性能监控 ==========

class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        self.metrics = {}
        self.lock = threading.Lock()
    
    def record(self, name: str, duration: float, success: bool = True):
        """记录性能指标"""
        with self.lock:
            if name not in self.metrics:
                self.metrics[name] = {
                    "count": 0,
                    "success": 0,
                    "failure": 0,
                    "total_time": 0.0,
                    "min_time": float('inf'),
                    "max_time": 0.0
                }
            
            metric = self.metrics[name]
            metric["count"] += 1
            metric["total_time"] += duration
            metric["min_time"] = min(metric["min_time"], duration)
            metric["max_time"] = max(metric["max_time"], duration)
            
            if success:
                metric["success"] += 1
            else:
                metric["failure"] += 1
    
    def get_stats(self, name: str) -> Optional[Dict]:
        """获取统计信息"""
        with self.lock:
            if name not in self.metrics:
                return None
            
            metric = self.metrics[name]
            if metric["count"] == 0:
                return metric
            
            return {
                **metric,
                "avg_time": metric["total_time"] / metric["count"],
                "success_rate": (metric["success"] / metric["count"] * 100)
            }
    
    def get_all_stats(self) -> Dict[str, Dict]:
        """获取所有统计信息"""
        with self.lock:
            return {name: self.get_stats(name) for name in self.metrics.keys()}


def monitor(name: str):
    """性能监控装饰器"""
    monitor_instance = PerformanceMonitor()
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start
                monitor_instance.record(name, duration, success=True)
                return result
            except Exception as e:
                duration = time.time() - start
                monitor_instance.record(name, duration, success=False)
                raise e
        
        wrapper.monitor = monitor_instance
        return wrapper
    return decorator


# ========== 示例 Skills ==========

@tool
@cached(ttl=300, max_size=50)
def expensive_calculation(n: int) -> int:
    """
    昂贵的计算（模拟耗时操作）
    
    Args:
        n: 计算参数
    
    Returns:
        计算结果
    """
    time.sleep(0.5)  # 模拟耗时
    return sum(range(n + 1))


@tool
@monitor("api_call")
def simulate_api_call(endpoint: str, delay: float = 0.1) -> Dict:
    """
    模拟 API 调用
    
    Args:
        endpoint: API 端点
        delay: 延迟时间
    
    Returns:
        API 响应
    """
    time.sleep(delay)
    return {"endpoint": endpoint, "status": "success", "timestamp": datetime.now().isoformat()}


# ========== 使用示例 ==========

def example_1_cache():
    """示例 1: 缓存优化"""
    print("\n" + "="*60)
    print("示例 1: 缓存优化")
    print("="*60)
    
    # 第一次调用（不缓存）
    print("\n第一次调用（不缓存）:")
    start = time.time()
    result1 = expensive_calculation.invoke({"n": 1000})
    elapsed1 = time.time() - start
    print(f"结果: {result1}, 耗时: {elapsed1:.2f}s")
    
    # 第二次调用（使用缓存）
    print("\n第二次调用（使用缓存）:")
    start = time.time()
    result2 = expensive_calculation.invoke({"n": 1000})
    elapsed2 = time.time() - start
    print(f"结果: {result2}, 耗时: {elapsed2:.2f}s")
    
    print(f"\n缓存加速: {elapsed1/elapsed2:.1f}x")
    print(f"\n缓存统计:")
    stats = expensive_calculation.cache_stats()
    print(f"命中率: {stats['hit_rate']:.2f}%")
    print(f"缓存大小: {stats['size']}")


def example_2_batch_processing():
    """示例 2: 批量处理"""
    print("\n" + "="*60)
    print("示例 2: 批量处理")
    print("="*60)
    
    processor = BatchProcessor(batch_size=5, timeout=2.0)
    
    # 模拟批量处理 API 调用
    items = [f"item_{i}" for i in range(13)]
    batches = []
    
    print("\n添加项目到批处理缓冲区:")
    for i, item in enumerate(items, 1):
        batch = processor.add(item)
        if batch:
            print(f"第 {i} 个项目触发批处理 (批次大小: {len(batch)})")
            batches.append(batch)
            print(f"  批次: {batch}")
        else:
            print(f"第 {i} 个项目已添加到缓冲区 (缓冲区大小: {processor.get_size()})")
    
    # 刷新剩余项目
    remaining = processor.flush()
    if remaining:
        print(f"\n刷新剩余项目 (批次大小: {len(remaining)})")
        batches.append(remaining)
        print(f"  批次: {remaining}")
    
    print(f"\n总共生成 {len(batches)} 个批次")


def example_3_lazy_loading():
    """示例 3: 懒加载"""
    print("\n" + "="*60)
    print("示例 3: 懒加载")
    print("="*60)
    
    def load_large_data():
        """加载大数据（模拟）"""
        print("  ⏳ 正在加载数据...")
        time.sleep(0.5)
        return {"data": [i for i in range(1000)], "loaded": True}
    
    # 创建懒加载器
    print("\n创建懒加载器:")
    lazy_data = LazyLoader(load_large_data)
    print(f"  已加载: {lazy_data.is_loaded}")
    
    # 第一次访问（触发加载）
    print("\n第一次访问 .value:")
    data = lazy_data.value
    print(f"  数据长度: {len(data['data'])}")
    print(f"  已加载: {lazy_data.is_loaded}")
    
    # 第二次访问（不重新加载）
    print("\n第二次访问 .value:")
    data2 = lazy_data.value
    print(f"  数据长度: {len(data2['data'])}")
    print(f"  已加载: {lazy_data.is_loaded}")


def example_4_resource_pool():
    """示例 4: 资源池"""
    print("\n" + "="*60)
    print("示例 4: 资源池")
    print("="*60)
    
    # 创建资源池（模拟数据库连接）
    pool = ResourcePool(
        factory=lambda: {"connection": f"conn_{time.time():.0f}", "in_use": False},
        max_size=3
    )
    
    print("\n初始状态:")
    print(pool.get_stats())
    
    # 获取资源
    print("\n获取 3 个资源:")
    resources = []
    for i in range(3):
        res = pool.acquire()
        resources.append(res)
        print(f"  获取资源 {i+1}: {res}")
    
    print(f"\n资源池状态:")
    print(pool.get_stats())
    
    # 尝试获取第 4 个资源（应该失败）
    print("\n尝试获取第 4 个资源:")
    try:
        res = pool.acquire()
        print(f"  获取成功: {res}")
    except Exception as e:
        print(f"  ❌ 获取失败: {e}")
    
    # 释放资源
    print("\n释放 2 个资源:")
    for i in range(2):
        pool.release(resources.pop())
    
    print(f"\n资源池状态:")
    print(pool.get_stats())
    
    # 再次获取资源
    print("\n再次获取资源:")
    res = pool.acquire()
    print(f"  获取成功: {res}")
    
    print(f"\n最终资源池状态:")
    print(pool.get_stats())


def example_5_performance_monitor():
    """示例 5: 性能监控"""
    print("\n" + "="*60)
    print("示例 5: 性能监控")
    print("="*60)
    
    # 多次调用 API
    print("\n执行多次 API 调用...")
    for i in range(5):
        simulate_api_call.invoke({"endpoint": f"/api/data{i}", "delay": 0.1})
    
    for i in range(3):
        simulate_api_call.invoke({"endpoint": f"/api/error{i}", "delay": 0.2})
    
    # 获取统计信息
    print("\n性能统计:")
    stats = simulate_api_call.monitor.get_stats("api_call")
    if stats:
        print(f"总调用次数: {stats['count']}")
        print(f"成功次数: {stats['success']}")
        print(f"失败次数: {stats['failure']}")
        print(f"成功率: {stats['success_rate']:.2f}%")
        print(f"平均耗时: {stats['avg_time']:.3f}s")
        print(f"最小耗时: {stats['min_time']:.3f}s")
        print(f"最大耗时: {stats['max_time']:.3f}s")


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 10: Skill 的性能优化".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_cache()
    example_2_batch_processing()
    example_3_lazy_loading()
    example_4_resource_pool()
    example_5_performance_monitor()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
