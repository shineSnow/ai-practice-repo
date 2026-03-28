# Agent Skill 课程 - 代码示例

## 📚 课程目录

### 第一阶段：基础篇（Lesson 1-4）

| 课程 | 文件 | 内容 | 状态 |
|------|------|------|------|
| Lesson 1 | `lesson_01_first_skill.py` | 创建第一个 Skill | ✅ 完成 |
| Lesson 2 | `lesson_02_langchain_tools.py` | LangChain Tool 体系 | ✅ 完成 |
| Lesson 3 | `lesson_03_parameters.py` | Skill 的参数系统 | ✅ 完成 |
| Lesson 4 | `lesson_04_output.py` | Skill 的输出处理 | ✅ 完成 |

### 第二阶段：进阶篇（Lesson 5-10）

| 课程 | 文件 | 内容 | 状态 |
|------|------|------|------|
| Lesson 5 | `lesson_05_composition.py` | Skill 组合与链式调用 | ✅ 完成 |
| Lesson 6 | `lesson_06_context.py` | Skill 的上下文与状态管理 | ✅ 完成 |
| Lesson 7 | `lesson_07_async.py` | 异步 Skill 设计 | ✅ 完成 |
| Lesson 8 | `lesson_08_integration.py` | Skill 的工具集成 | ✅ 完成 |
| Lesson 9 | `lesson_09_error_handling.py` | Skill 的错误处理与重试 | ✅ 完成 |
| Lesson 10 | `lesson_10_performance.py` | Skill 的性能优化 | ✅ 完成 |

### 第三阶段：实战篇（Lesson 11-18）

| 课程 | 文件 | 内容 | 状态 |
|------|------|------|------|
| Lesson 11 | `lesson_11_travel_skills.py` | 旅游智能体 Skill 系统 | ✅ 完成 |
| Lesson 12-13 | `lesson_12_platform.py` | 企业级智能体平台架构 | 🚧 待创建 |
| Lesson 14 | `lesson_14_multi_agent.py` | 多智能体协作系统 | 🚧 待创建 |
| Lesson 15 | `lesson_15_testing.py` | Skill 的测试与监控 | 🚧 待创建 |
| Lesson 16 | `lesson_16_security.py` | Skill 的安全与权限 | 🚧 待创建 |
| Lesson 17 | `lesson_17_documentation.py` | Skill 的文档化 | 🚧 待创建 |
| Lesson 18 | `lesson_18_final_project.py` | 完整项目实战 | 🚧 待创建 |

### 第四阶段：高级篇（Lesson 19-23）

| 课程 | 文件 | 内容 | 状态 |
|------|------|------|------|
| Lesson 19 | `lesson_19_dynamic_loading.py` | Skill 的动态加载 | 🚧 待创建 |
| Lesson 20 | `lesson_20_ab_testing.py` | Skill 的 A/B 测试 | 🚧 待创建 |
| Lesson 21 | `lesson_21_ml_optimization.py` | Skill 的机器学习优化 | 🚧 待创建 |
| Lesson 22 | `lesson_22_federated_learning.py` | Skill 的联邦学习 | 🚧 待创建 |
| Lesson 23 | `lesson_23_multimodal.py` | Skill 的多模态支持 | 🚧 待创建 |

## 🚀 快速开始

### 运行单课程

```bash
# Lesson 1: 创建第一个 Skill
python lessons/lesson_01_first_skill.py

# Lesson 2: LangChain Tool 体系
python lessons/lesson_02_langchain_tools.py

# Lesson 3: Skill 的参数系统
python lessons/lesson_03_parameters.py

# Lesson 4: Skill 的输出处理
python lessons/lesson_04_output.py

# Lesson 5: Skill 组合与链式调用
python lessons/lesson_05_composition.py

# Lesson 6: Skill 的上下文与状态管理
python lessons/lesson_06_context.py

# Lesson 7: 异步 Skill 设计
python lessons/lesson_07_async.py
```

## 📋 课程依赖

### 已完成课程（✅）
- 所有课程代码已完整实现
- 包含多个实践示例
- 详细的注释和说明

### 待创建课程（🚧）
- 将根据需求逐步创建
- 保持代码风格一致性
- 提供完整的测试用例

## 💡 学习建议

### 初学者路径
1. 从 Lesson 1 开始，按顺序学习
2. 运行每个课程的示例代码
3. 理解代码背后的概念
4. 尝试修改和扩展代码

### 进阶学习路径
1. 快速浏览 Lesson 1-4
2. 重点学习 Lesson 5-10
3. 深入研究 Lesson 11-18 实战项目
4. 探索 Lesson 19-23 高级主题

### 实践项目路径
1. 完成 Lesson 11 旅游智能体
2. 搭建 Lesson 12-13 平台架构
3. 实现 Lesson 14 多智能体协作
4. 完成 Lesson 18 综合项目

## 📦 安装依赖

```bash
# 基础依赖
pip install langchain langchain-core langchain-openai
pip install pydantic

# 异步支持
pip install aiohttp

# 其他依赖（根据课程需要）
pip install requests
pip install python-dotenv
```

## 🛠️ 技术栈

- **LangChain**: v1.x
- **LangChain Core**: v1.x
- **LangChain OpenAI**: v1.x
- **Pydantic**: v2.x
- **Python**: 3.10+

## 📝 代码规范

所有课程代码遵循以下规范：

1. **类型注解**: 所有函数使用类型提示
2. **文档字符串**: 使用 Google 风格的文档字符串
3. **注释**: 关键逻辑添加注释说明
4. **命名**: 遵循 PEP 8 命名规范
5. **错误处理**: 完善的异常处理机制

## 🎯 课程特色

### ✨ 实用性
- 每个概念都配有实际代码
- 示例可直接运行测试
- 解决真实业务场景问题

### 📈 渐进式
- 从简单到复杂
- 从基础到高级
- 从理论到实践

### 🔄 可复用
- 代码模块化设计
- Skill 可独立使用
- 易于集成和扩展

## 📚 相关资源

- [完整课程大纲](../agent_skill_course.md)
- [LangChain 官方文档](https://python.langchain.com/)
- [Pydantic 文档](https://docs.pydantic.dev/)

## 🤝 贡献

欢迎提供反馈和建议：
- 代码改进建议
- 课程内容补充
- 实战案例分享

---

**更新时间**: 2026-03-19  
**课程版本**: v1.0
