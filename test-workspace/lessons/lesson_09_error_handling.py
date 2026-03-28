"""
Lesson 9: Skill 的错误处理与重试
学习目标:
1. 理解错误类型分类
2. 掌握重试策略设计
3. 学习降级机制
4. 实现熔断器模式
"""

from langchain_core.tools import tool
from langchain_core.pydantic_v1 import BaseModel, Field
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime, timedelta
from enum import Enum
import time
import random


# ========== 错误类型定义 ==========

class ErrorType(str, Enum):
    """错误类型"""
    NETWORK = "network"           # 网络错误
    TIMEOUT = "timeout"           # 超时错误
    VALIDATION = "validation"     # 验证错误
    BUSINESS = "business"         # 业务错误
    SYSTEM = "system"            # 系统错误
    UNKNOWN = "unknown"          # 未知错误


class SkillError(Exception):
    """基础 Skill 错误"""
    def __init__(self, message: str, error_type: ErrorType = ErrorType.UNKNOWN, details: Dict = None):
        self.message = message
        self.error_type = error_type
        self.details = details or {}
        super().__init__(self.message)


# ========== 重试策略 ==========

class RetryStrategy:
    """重试策略"""
    
    def __init__(self, max_attempts: int = 3, base_delay: float = 1.0, max_delay: float = 10.0, 
                 backoff_factor: float = 2.0, retry_on_errors: List[ErrorType] = None):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_factor = backoff_factor
        self.retry_on_errors = retry_on_errors or [
            ErrorType.NETWORK, ErrorType.TIMEOUT, ErrorType.SYSTEM
        ]
    
    def should_retry(self, error: SkillError, attempt: int) -> bool:
        """判断是否应该重试"""
        return (
            attempt < self.max_attempts and
            error.error_type in self.retry_on_errors
        )
    
    def get_delay(self, attempt: int) -> float:
        """获取重试延迟时间（指数退避）"""
        delay = self.base_delay * (self.backoff_factor ** (attempt - 1))
        return min(delay, self.max_delay)


class RetryableSkill:
    """可重试的 Skill 包装器"""
    
    def __init__(self, skill, retry_strategy: RetryStrategy = None):
        self.skill = skill
        self.retry_strategy = retry_strategy or RetryStrategy()
        self.retry_stats = {"total": 0, "success": 0, "failed": 0, "retries": 0}
    
    def execute_with_retry(self, *args, **kwargs):
        """带重试执行"""
        self.retry_stats["total"] += 1
        attempt = 0
        
        while True:
            attempt += 1
            try:
                result = self.skill.invoke(*args, **kwargs)
                self.retry_stats["success"] += 1
                if attempt > 1:
                    self.retry_stats["retries"] += (attempt - 1)
                return result
            
            except SkillError as e:
                if self.retry_strategy.should_retry(e, attempt):
                    delay = self.retry_strategy.get_delay(attempt)
                    print(f"⚠️  第 {attempt} 次尝试失败: {e.message}")
                    print(f"⏳ {delay:.2f} 秒后重试...")
                    time.sleep(delay)
                else:
                    self.retry_stats["failed"] += 1
                    raise SkillError(
                        f"重试 {attempt} 次后仍然失败",
                        error_type=e.error_type,
                        details={"original_error": e.message}
                    )
            
            except Exception as e:
                self.retry_stats["failed"] += 1
                raise SkillError(
                    f"未知错误: {str(e)}",
                    error_type=ErrorType.UNKNOWN
                )
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        return self.retry_stats.copy()


# ========== 降级机制 ==========

class FallbackStrategy:
    """降级策略"""
    
    def __init__(self):
        self.fallback_handlers = {}
    
    def register_fallback(self, error_type: ErrorType, handler: Callable):
        """注册降级处理器"""
        self.fallback_handlers[error_type] = handler
    
    def get_fallback_result(self, error: SkillError, *args, **kwargs) -> Any:
        """获取降级结果"""
        handler = self.fallback_handlers.get(error.error_type)
        if handler:
            return handler(error, *args, **kwargs)
        return None


class SkillWithFallback:
    """带降级的 Skill"""
    
    def __init__(self, skill, fallback_strategy: FallbackStrategy = None):
        self.skill = skill
        self.fallback_strategy = fallback_strategy or FallbackStrategy()
    
    def execute_with_fallback(self, *args, **kwargs):
        """带降级执行"""
        try:
            return self.skill.invoke(*args, **kwargs)
        except SkillError as e:
            fallback_result = self.fallback_strategy.get_fallback_result(e, *args, **kwargs)
            if fallback_result is not None:
                print(f"🔄 使用降级方案: {e.error_type}")
                return fallback_result
            raise e


# ========== 熔断器模式 ==========

class CircuitBreakerState(str, Enum):
    """熔断器状态"""
    CLOSED = "closed"       # 关闭（正常）
    OPEN = "open"           # 开启（熔断）
    HALF_OPEN = "half_open"  # 半开（尝试恢复）


class CircuitBreaker:
    """熔断器"""
    
    def __init__(self, failure_threshold: int = 5, timeout: float = 60.0):
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.state = CircuitBreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time = None
    
    def record_success(self):
        """记录成功"""
        if self.state == CircuitBreakerState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= 3:
                self.state = CircuitBreakerState.CLOSED
                self.failure_count = 0
                self.success_count = 0
                print("✅ 熔断器已关闭，服务恢复正常")
        else:
            self.failure_count = max(0, self.failure_count - 1)
    
    def record_failure(self):
        """记录失败"""
        self.failure_count += 1
        self.last_failure_time = datetime.now()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitBreakerState.OPEN
            print(f"⚠️  熔断器已开启，连续失败 {self.failure_count} 次")
    
    def can_execute(self) -> bool:
        """判断是否可以执行"""
        if self.state == CircuitBreakerState.CLOSED:
            return True
        
        if self.state == CircuitBreakerState.OPEN:
            if (datetime.now() - self.last_failure_time).total_seconds() >= self.timeout:
                self.state = CircuitBreakerState.HALF_OPEN
                self.success_count = 0
                print("🔧 熔断器半开，尝试恢复服务...")
                return True
            return False
        
        return True


class SkillWithCircuitBreaker:
    """带熔断器的 Skill"""
    
    def __init__(self, skill, circuit_breaker: CircuitBreaker = None):
        self.skill = skill
        self.circuit_breaker = circuit_breaker or CircuitBreaker()
    
    def execute_with_protection(self, *args, **kwargs):
        """带保护执行"""
        if not self.circuit_breaker.can_execute():
            raise SkillError(
                "熔断器开启，服务暂时不可用",
                error_type=ErrorType.SYSTEM,
                details={"state": self.circuit_breaker.state}
            )
        
        try:
            result = self.skill.invoke(*args, **kwargs)
            self.circuit_breaker.record_success()
            return result
        except SkillError as e:
            self.circuit_breaker.record_failure()
            raise e


# ========== 模拟不稳定的 Skill ==========

class UnstableAPISkill:
    """不稳定的 API Skill（用于测试）"""
    
    def __init__(self, failure_rate: float = 0.3):
        self.failure_rate = failure_rate
        self.call_count = 0
    
    @tool
    def call_api(self, endpoint: str) -> str:
        """
        模拟不稳定的 API 调用
        
        Args:
            endpoint: API 端点
        
        Returns:
            API 响应
        """
        self.call_count += 1
        
        # 随机失败
        if random.random() < self.failure_rate:
            raise SkillError(
                f"API 调用失败（模拟失败）",
                error_type=random.choice([ErrorType.NETWORK, ErrorType.TIMEOUT])
            )
        
        return f"✅ API 调用成功: {endpoint} (调用次数: {self.call_count})"


# ========== 综合示例 ==========

def example_1_retry():
    """示例 1: 重试机制"""
    print("\n" + "="*60)
    print("示例 1: 重试机制")
    print("="*60)
    
    # 创建不稳定的 API
    api = UnstableAPISkill(failure_rate=0.6)
    
    # 创建可重试的 Skill
    retry_strategy = RetryStrategy(max_attempts=5, base_delay=0.5)
    retryable_api = RetryableSkill(api.call_api, retry_strategy)
    
    print("\n调用不稳定 API...")
    try:
        result = retryable_api.execute_with_retry({"endpoint": "/api/data"})
        print(result)
    except SkillError as e:
        print(f"❌ 最终失败: {e.message}")
    
    # 查看统计
    print(f"\n重试统计:")
    stats = retryable_api.get_stats()
    print(f"总调用: {stats['total']}")
    print(f"成功: {stats['success']}")
    print(f"失败: {stats['failed']}")
    print(f"重试次数: {stats['retries']}")


def example_2_fallback():
    """示例 2: 降级机制"""
    print("\n" + "="*60)
    print("示例 2: 降级机制")
    print("="*60)
    
    api = UnstableAPISkill(failure_rate=0.5)
    
    # 创建降级策略
    fallback_strategy = FallbackStrategy()
    fallback_strategy.register_fallback(
        ErrorType.NETWORK,
        lambda e, *args, **kwargs: f"🔄 网络错误，使用缓存数据"
    )
    fallback_strategy.register_fallback(
        ErrorType.TIMEOUT,
        lambda e, *args, **kwargs: f"⏰ 超时错误，使用默认数据"
    )
    
    # 创建带降级的 Skill
    api_with_fallback = SkillWithFallback(api.call_api, fallback_strategy)
    
    # 多次调用
    for i in range(5):
        print(f"\n第 {i+1} 次调用:")
        try:
            result = api_with_fallback.execute_with_fallback({"endpoint": "/api/data"})
            print(result)
        except SkillError as e:
            print(f"❌ 失败: {e.message}")


def example_3_circuit_breaker():
    """示例 3: 熔断器"""
    print("\n" + "="*60)
    print("示例 3: 熔断器")
    print("="*60)
    
    api = UnstableAPISkill(failure_rate=0.8)
    
    # 创建带熔断器的 Skill
    circuit_breaker = CircuitBreaker(failure_threshold=3, timeout=5.0)
    api_with_circuit_breaker = SkillWithCircuitBreaker(api.call_api, circuit_breaker)
    
    # 连续调用
    print("\n连续调用 API...")
    for i in range(10):
        print(f"\n调用 {i+1}:")
        try:
            result = api_with_circuit_breaker.execute_with_protection({"endpoint": f"/api/endpoint{i}"})
            print(result)
        except SkillError as e:
            print(f"❌ {e.message}")
        
        # 熔断后等待恢复
        if api_with_circuit_breaker.circuit_breaker.state == CircuitBreakerState.OPEN:
            print("等待熔断器恢复...")
            time.sleep(6)


def example_4_combined():
    """示例 4: 综合应用（重试+降级+熔断）"""
    print("\n" + "="*60)
    print("示例 4: 综合应用（重试+降级+熔断）")
    print("="*60)
    
    api = UnstableAPISkill(failure_rate=0.4)
    
    # 组合所有保护机制
    class ProtectedSkill:
        """完全保护的 Skill"""
        
        def __init__(self, skill):
            self.skill = skill
            self.retry_strategy = RetryStrategy(max_attempts=3, base_delay=0.5)
            self.fallback_strategy = FallbackStrategy()
            self.circuit_breaker = CircuitBreaker(failure_threshold=4, timeout=10.0)
            
            # 注册降级处理器
            self.fallback_strategy.register_fallback(
                ErrorType.NETWORK,
                lambda e, *args, **kwargs: "🔄 使用缓存数据（网络错误降级）"
            )
        
        def execute(self, *args, **kwargs):
            """执行 Skill"""
            # 1. 熔断器检查
            if not self.circuit_breaker.can_execute():
                raise SkillError("服务暂时不可用（熔断）", error_type=ErrorType.SYSTEM)
            
            # 2. 重试机制
            attempt = 0
            while attempt < self.retry_strategy.max_attempts:
                attempt += 1
                try:
                    result = self.skill.invoke(*args, **kwargs)
                    self.circuit_breaker.record_success()
                    return result
                except SkillError as e:
                    if attempt < self.retry_strategy.max_attempts:
                        delay = self.retry_strategy.get_delay(attempt)
                        print(f"⚠️  重试 {attempt}/{self.retry_strategy.max_attempts}, {delay:.2f}s 后...")
                        time.sleep(delay)
                    else:
                        self.circuit_breaker.record_failure()
                        
                        # 3. 降级处理
                        fallback_result = self.fallback_strategy.get_fallback_result(e, *args, **kwargs)
                        if fallback_result:
                            return fallback_result
                        raise e
    
    protected_api = ProtectedSkill(api.call_api)
    
    # 多次调用
    print("\n开始调用受保护的 API...")
    for i in range(8):
        print(f"\n【调用 {i+1}】")
        try:
            result = protected_api.execute({"endpoint": f"/api/data{i}"})
            print(result)
        except SkillError as e:
            print(f"❌ 失败: {e.message}")


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 9: Skill 的错误处理与重试".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_retry()
    example_2_fallback()
    example_3_circuit_breaker()
    example_4_combined()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
