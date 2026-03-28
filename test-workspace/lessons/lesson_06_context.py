"""
Lesson 6: Skill 的上下文与状态管理
学习目标:
1. 理解智能体状态设计
2. 掌握上下文传递机制
3. 学习会话记忆实现
4. 实现多轮对话管理
"""

from langchain_core.tools import tool
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass, field
import json


# ========== 状态模型 ==========

@dataclass
class ConversationState:
    """对话状态"""
    user_id: str
    session_id: str
    messages: List[Dict[str, Any]] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class TravelPlanState:
    """旅行计划状态"""
    user_id: str
    destination: Optional[str] = None
    budget: Optional[float] = None
    dates: Optional[Dict[str, str]] = None
    preferences: Dict[str, Any] = field(default_factory=dict)
    selected_flight: Optional[Dict] = None
    selected_hotel: Optional[Dict] = None
    status: str = "planning"  # planning, confirmed, cancelled


# ========== 上下文管理器 ==========

class ContextManager:
    """上下文管理器"""
    
    def __init__(self):
        self.states: Dict[str, ConversationState] = {}
        self.context_history: Dict[str, List[Dict]] = {}
    
    def create_session(self, user_id: str, session_id: str) -> ConversationState:
        """创建新会话"""
        state = ConversationState(
            user_id=user_id,
            session_id=session_id
        )
        key = f"{user_id}:{session_id}"
        self.states[key] = state
        return state
    
    def get_state(self, user_id: str, session_id: str) -> Optional[ConversationState]:
        """获取会话状态"""
        key = f"{user_id}:{session_id}"
        return self.states.get(key)
    
    def update_context(self, user_id: str, session_id: str, context: Dict):
        """更新上下文"""
        state = self.get_state(user_id, session_id)
        if state:
            state.context.update(context)
            state.updated_at = datetime.now()
    
    def add_message(self, user_id: str, session_id: str, role: str, content: str):
        """添加消息到历史"""
        state = self.get_state(user_id, session_id)
        if state:
            state.messages.append({
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat()
            })
            state.updated_at = datetime.now()
    
    def get_context(self, user_id: str, session_id: str) -> Dict:
        """获取当前上下文"""
        state = self.get_state(user_id, session_id)
        return state.context if state else {}
    
    def get_message_history(self, user_id: str, session_id: str, limit: int = 10) -> List[Dict]:
        """获取消息历史"""
        state = self.get_state(user_id, session_id)
        if not state:
            return []
        return state.messages[-limit:]


# ========== 会话记忆 Skill ==========

class ConversationMemory:
    """会话记忆"""
    
    def __init__(self, max_messages: int = 100):
        self.messages: List[Dict] = []
        self.max_messages = max_messages
        self.summary: Optional[str] = None
        self.summary_tokens: int = 0
    
    def add_message(self, role: str, content: str):
        """添加消息"""
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        
        # 限制消息数量
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-self.max_messages:]
    
    def get_recent_messages(self, n: int = 10) -> List[Dict]:
        """获取最近的消息"""
        return self.messages[-n:]
    
    def get_full_history(self) -> List[Dict]:
        """获取完整历史"""
        return self.messages
    
    def summarize_old_messages(self, n_keep: int = 5):
        """总结旧消息"""
        if len(self.messages) <= n_keep:
            return
        
        old_messages = self.messages[:-n_keep]
        summary_parts = [f"{msg['role']}: {msg['content'][:50]}..." for msg in old_messages]
        self.summary = " | ".join(summary_parts)
        self.messages = self.messages[-n_keep:]
    
    def clear(self):
        """清空记忆"""
        self.messages = []
        self.summary = None


# ========== 状态机 Skill ==========

class StateMachine:
    """状态机"""
    
    def __init__(self, initial_state: str = "idle"):
        self.current_state = initial_state
        self.transitions = {}
        self.state_handlers = {}
    
    def add_transition(self, from_state: str, event: str, to_state: str):
        """添加状态转换"""
        if from_state not in self.transitions:
            self.transitions[from_state] = {}
        self.transitions[from_state][event] = to_state
    
    def set_handler(self, state: str, handler):
        """设置状态处理器"""
        self.state_handlers[state] = handler
    
    def trigger(self, event: str, *args, **kwargs) -> Any:
        """触发事件"""
        if self.current_state not in self.transitions:
            raise ValueError(f"当前状态 {self.current_state} 没有定义转换")
        
        if event not in self.transitions[self.current_state]:
            raise ValueError(f"状态 {self.current_state} 无法处理事件 {event}")
        
        next_state = self.transitions[self.current_state][event]
        
        # 执行状态处理器
        handler = self.state_handlers.get(next_state)
        result = None
        if handler:
            result = handler(*args, **kwargs)
        
        # 转换状态
        print(f"状态转换: {self.current_state} → {next_state}")
        self.current_state = next_state
        
        return result
    
    def get_state(self) -> str:
        """获取当前状态"""
        return self.current_state


# ========== 旅行规划状态机 ==========

class TravelPlannerStateMachine(StateMachine):
    """旅行规划状态机"""
    
    def __init__(self):
        super().__init__("idle")
        self.setup_transitions()
        self.setup_handlers()
        self.plan_data = {}
    
    def setup_transitions(self):
        """设置转换规则"""
        self.add_transition("idle", "start", "collecting_destination")
        self.add_transition("collecting_destination", "set_destination", "collecting_budget")
        self.add_transition("collecting_budget", "set_budget", "collecting_dates")
        self.add_transition("collecting_dates", "set_dates", "planning")
        self.add_transition("planning", "confirm", "confirmed")
        self.add_transition("planning", "cancel", "cancelled")
        self.add_transition("confirmed", "reset", "idle")
    
    def setup_handlers(self):
        """设置处理器"""
        self.set_handler("collecting_destination", self._handle_destination)
        self.set_handler("collecting_budget", self._handle_budget)
        self.set_handler("collecting_dates", self._handle_dates)
        self.set_handler("planning", self._handle_planning)
        self.set_handler("confirmed", self._handle_confirmed)
    
    def _handle_destination(self, destination: str):
        """处理目的地"""
        self.plan_data["destination"] = destination
        return f"已选择目的地: {destination}"
    
    def _handle_budget(self, budget: float):
        """处理预算"""
        self.plan_data["budget"] = budget
        return f"已设置预算: ¥{budget}"
    
    def _handle_dates(self, start_date: str, end_date: str):
        """处理日期"""
        self.plan_data["dates"] = {"start": start_date, "end": end_date}
        return f"已设置日期: {start_date} 至 {end_date}"
    
    def _handle_planning(self):
        """处理规划"""
        plan = self._generate_plan()
        return f"\n✈️  旅行计划:\n{plan}"
    
    def _handle_confirmed(self):
        """处理确认"""
        return "✅ 旅行计划已确认！"
    
    def _generate_plan(self):
        """生成计划"""
        return f"""
目的地: {self.plan_data.get('destination')}
预算: ¥{self.plan_data.get('budget')}
日期: {self.plan_data.get('dates', {}).get('start')} 至 {self.plan_data.get('dates', {}).get('end')}
状态: {self.current_state}
"""


# ========== 多轮对话管理器 ==========

class MultiTurnDialogManager:
    """多轮对话管理器"""
    
    def __init__(self):
        self.context_manager = ContextManager()
        self.conversation_memory = ConversationMemory()
        self.state_machine = TravelPlannerStateMachine()
    
    def process_message(self, user_id: str, session_id: str, message: str) -> str:
        """处理用户消息"""
        # 创建会话（如果不存在）
        if not self.context_manager.get_state(user_id, session_id):
            self.context_manager.create_session(user_id, session_id)
        
        # 添加用户消息
        self.context_manager.add_message(user_id, session_id, "user", message)
        self.conversation_memory.add_message("user", message)
        
        # 获取上下文
        context = self.context_manager.get_context(user_id, session_id)
        
        # 生成响应
        response = self._generate_response(message, context)
        
        # 添加助手消息
        self.context_manager.add_message(user_id, session_id, "assistant", response)
        self.conversation_memory.add_message("assistant", response)
        
        return response
    
    def _generate_response(self, message: str, context: Dict) -> str:
        """生成响应"""
        state = self.state_machine.get_state()
        
        if state == "idle":
            if "想去" in message or "计划" in message:
                return "请问您想去哪个城市旅行？"
        
        elif state == "collecting_destination":
            self.state_machine.trigger("set_destination", message)
            return "好的！请问您的预算是多少？"
        
        elif state == "collecting_budget":
            try:
                budget = float(message.replace("¥", "").replace("元", ""))
                self.state_machine.trigger("set_budget", budget)
                return "请告诉我您的出行日期（开始和结束日期）"
            except ValueError:
                return "请输入有效的金额，例如：5000"
        
        elif state == "collecting_dates":
            parts = message.split("至")
            if len(parts) == 2:
                self.state_machine.trigger("set_dates", parts[0].strip(), parts[1].strip())
                plan = self.state_machine.trigger("planning")
                return f"{plan}\n\n确认这个计划吗？（确认/取消）"
        
        elif state == "planning":
            if "确认" in message:
                result = self.state_machine.trigger("confirm")
                self.state_machine.trigger("reset")
                return result
            elif "取消" in message:
                self.state_machine.trigger("cancel")
                self.state_machine.trigger("reset")
                return "已取消旅行计划"
        
        return "我没有理解您的意思，请重新说明。"


# ========== 使用示例 ==========

def example_1_context_manager():
    """示例 1: 上下文管理"""
    print("\n" + "="*60)
    print("示例 1: 上下文管理")
    print("="*60)
    
    manager = ContextManager()
    
    # 创建会话
    state = manager.create_session("user123", "session001")
    print(f"\n创建会话: {state.session_id}")
    
    # 更新上下文
    manager.update_context("user123", "session001", {"destination": "北京", "budget": 5000})
    print("更新上下文")
    
    # 添加消息
    manager.add_message("user123", "session001", "user", "我想去北京旅行")
    manager.add_message("user123", "session001", "assistant", "好的，请告诉我您的预算")
    
    # 获取上下文
    context = manager.get_context("user123", "session001")
    print(f"\n当前上下文: {context}")
    
    # 获取消息历史
    history = manager.get_message_history("user123", "session001")
    print(f"\n消息历史 ({len(history)} 条):")
    for msg in history:
        print(f"  {msg['role']}: {msg['content']}")


def example_2_conversation_memory():
    """示例 2: 会话记忆"""
    print("\n" + "="*60)
    print("示例 2: 会话记忆")
    print("="*60)
    
    memory = ConversationMemory()
    
    # 添加消息
    messages = [
        ("user", "你好"),
        ("assistant", "您好！有什么可以帮助您的？"),
        ("user", "我想查询天气"),
        ("assistant", "请问您想查询哪个城市的天气？"),
        ("user", "北京"),
        ("assistant", "北京今天天气晴，温度18°C")
    ]
    
    for role, content in messages:
        memory.add_message(role, content)
    
    print(f"\n总消息数: {len(memory.messages)}")
    print(f"\n最近3条消息:")
    for msg in memory.get_recent_messages(3):
        print(f"  {msg['role']}: {msg['content']}")
    
    # 总结旧消息
    memory.summarize_old_messages(n_keep=3)
    print(f"\n总结后消息数: {len(memory.messages)}")
    if memory.summary:
        print(f"总结: {memory.summary}")


def example_3_state_machine():
    """示例 3: 状态机"""
    print("\n" + "="*60)
    print("示例 3: 状态机旅行规划")
    print("="*60)
    
    planner = TravelPlannerStateMachine()
    
    print(f"\n初始状态: {planner.get_state()}")
    
    # 触发一系列事件
    planner.trigger("start")
    planner.trigger("set_destination", "上海")
    planner.trigger("set_budget", 5000)
    planner.trigger("set_dates", "2024-05-01", "2024-05-05")
    
    plan = planner.trigger("planning")
    print(plan)
    
    planner.trigger("confirm")
    print(f"\n最终状态: {planner.get_state()}")


def example_4_multi_turn_dialog():
    """示例 4: 多轮对话"""
    print("\n" + "="*60)
    print("示例 4: 多轮对话管理")
    print("="*60)
    
    manager = MultiTurnDialogManager()
    
    # 模拟对话
    dialog = [
        "我计划一次旅行",
        "想去杭州",
        "3000",
        "2024-06-01至2024-06-05",
        "确认"
    ]
    
    print("\n开始对话...")
    for i, message in enumerate(dialog, 1):
        print(f"\n【用户】{message}")
        response = manager.process_message("user123", "session001", message)
        print(f"【助手】{response}")


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 6: Skill 的上下文与状态管理".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_context_manager()
    example_2_conversation_memory()
    example_3_state_machine()
    example_4_multi_turn_dialog()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
