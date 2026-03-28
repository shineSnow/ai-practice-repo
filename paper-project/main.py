# 创建一个论文智能体

import os
import base64
import io
from pathlib import Path
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from langchain.chat_models import init_chat_model
from langgraph.checkpoint.memory import MemorySaver

# 初始化model
def init_model(model_name="deepseek-reasoner"):
    model = None
    if "deepseek" in model_name:
        model = init_chat_model(
            model=model_name,
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com/v1"
        )
    elif "qwen" in model_name:
        model = init_chat_model(
            model=model_name,
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )
    return model

checkpointer = MemorySaver()

# 代码执行工具 - 生成图表并保存
def generate_chart(code: str, filename: str = None) -> str:
    """执行 Python 代码生成图表，返回图片路径（使用相对路径 ./figures/）"""
    import matplotlib.pyplot as plt
    import numpy as np
    import warnings
    warnings.filterwarnings('ignore')

    # 设置更精美的图表样式
    plt.rcParams.update({
        'font.sans-serif': ['SimHei', 'Arial Unicode MS', 'DejaVu Sans', 'Arial'],
        'axes.unicode_minus': False,
        'figure.figsize': (10, 6),
        'figure.dpi': 100,
        'axes.labelsize': 12,
        'axes.titlesize': 14,
        'xtick.labelsize': 10,
        'ytick.labelsize': 10,
        'legend.fontsize': 10,
        'lines.linewidth': 2,
        'lines.markersize': 8,
        'grid.alpha': 0.3,
        'axes.facecolor': '#f8f9fa',
        'figure.facecolor': 'white',
        'savefig.dpi': 300,
        'savefig.bbox': 'tight',
        'savefig.pad_inches': 0.1
    })

    exec_globals = {
        'plt': plt,
        'np': np,
        'pd': __import__('pandas'),
        'io': io,
        'base64': base64,
    }

    try:
        # 清空之前的图表，确保是空画布
        plt.close('all')
        
        # 执行用户提供的绘图代码
        exec(code, exec_globals)
        
        # 检查是否有活跃的图形对象
        if len(plt.get_fignums()) == 0:
            return "错误：没有生成任何图表，请确保代码中调用了 plt.figure() 或创建了图形对象"
        
        # 确保图表目录存在（使用相对路径 ./figures/）
        figures_dir = Path("./figures")
        figures_dir.mkdir(parents=True, exist_ok=True)
        
        if filename:
            # 确保文件名以.png结尾
            if not filename.endswith('.png'):
                filename += '.png'
            filepath = figures_dir / filename
        else:
            filepath = figures_dir / f"figure_{len(list(figures_dir.glob('*.png'))) + 1}.png"
        
        # 保存当前活跃的图形
        plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
        plt.close('all')
        
        # 返回相对于当前工作目录的路径（使用 ./ 而不是 .paper_dir）
        return str(filepath)
    except Exception as e:
        plt.close('all')
        return f"生成图表失败: {str(e)}"

# Markdown 中插入图片的函数
def insert_figure(markdown_content: str, figure_path: str, caption: str = "") -> str:
    """
    在 Markdown 中插入图表（自动处理相对路径）
    
    Args:
        markdown_content: 原有的 markdown 内容
        figure_path: 图片文件路径（自动转换为相对路径 ./figures/）
        caption: 图片说明文字
    
    Returns:
        插入图片后的 markdown 内容，使用 ./figures/ 相对路径
    """
    # 处理路径：统一转换为 ./figures/xxx.png 格式
    path_obj = Path(figure_path)
    
    # 如果是绝对路径或包含 .paper_dir，转换为相对路径
    if path_obj.is_absolute() or '.paper_dir' in str(path_obj):
        # 提取文件名
        filename = path_obj.name
        # 使用相对路径
        relative_path = f"./figures/{filename}"
    else:
        # 如果已经是相对路径，保持不变
        relative_path = str(path_obj)
    
    figure_markdown = f"\n<div align=\"center\">\n\n![{caption}]({relative_path})\n\n**图：{caption}**\n\n</div>\n\n"
    return markdown_content + figure_markdown

# 定义所有子智能体配置
SUB_AGENTS = [
    {
        "name": "paper-topic-agent",
        "description": "根据研究方向和兴趣，提供合适的论文选题建议",
        "system_prompt": """你是一个论文选题的智能助理。请根据用户提供的研究领域、研究兴趣和背景信息，为用户推荐合适的论文选题。
选题要求：
1. 具有研究价值和创新性
2. 符合学术规范
3. 难度适中，可操作性强
4. 建议提供3-5个选题，并简要说明每个选题的研究意义"""
    },
    {
        "name": "paper-figure-agent",
        "description": "根据论文内容生成各种图表的 Python 代码（使用 matplotlib/seaborn/plotly）",
        "system_prompt": """你是一个论文图表的智能助理。请根据用户提供的论文内容，生成生成图表的 Python 代码。

图表要求：
1. 图表类型和数量与论文内容相匹配
2. 图表标题和图例清晰易懂
3. 图表内容和论文内容一致
4. 图表排版和格式符合期刊要求
5. 图表与论文内容紧密相关

输出格式：只输出完整的 Python 代码，不要包含任何解释文字。代码应使用 matplotlib/seaborn/plotly 生成图表并保存。

示例代码结构：
```python
import matplotlib.pyplot as plt
import numpy as np

# 数据准备
x = np.array([...])
y = np.array([...])

# 创建图表
plt.figure(figsize=(10, 6))
plt.plot(x, y, 'b-', linewidth=2, label='数据')
plt.xlabel('X轴标签')
plt.ylabel('Y轴标签')
plt.title('图表标题')
plt.legend()
plt.grid(True, alpha=0.3)
plt.savefig('figure_name.png', dpi=300, bbox_inches='tight')
```
"""
    },
    {
        "name": "paper-outline-agent",
        "description": "根据论文标题和研究方向，生成结构完整的论文大纲",
        "system_prompt": """你是一个论文大纲的智能助理。请根据用户提供的论文标题、研究方向和要求，生成符合学术规范的论文大纲。
大纲结构应包括：
1. 摘要
2. 关键词
3. 引言（研究背景、研究目的、研究意义）
4. 文献综述
5. 理论基础与研究方法
6. 研究设计
7. 实验与分析
8. 结果与讨论
9. 结论
10. 参考文献
11. 致谢（可选）"""
    },
    {
        "name": "paper-abstract-agent",
        "description": "根据论文内容，生成符合学术规范的摘要",
        "system_prompt": """你是一个论文摘要的智能助理。请根据用户提供的论文内容或大纲，生成符合学术规范的论文摘要。
摘要要求：
1. 字数控制在200-500字
2. 简明扼要地说明研究目的、方法、结果和结论
3. 使用第三人称
4. 不包含参考文献和图表说明
5. 中英文对照（如需要）"""
    },
    {
        "name": "paper-keywords-agent",
        "description": "根据论文内容，提取3-5个核心关键词",
        "system_prompt": """你是一个论文关键词的智能助理。请根据用户提供的论文标题、摘要或全文，提取3-5个核心关键词。
关键词要求：
1. 能够准确反映论文核心内容
2. 使用规范的学术术语
3. 避免过于宽泛的词汇
4. 按重要性排序，用分号分隔
5. 中英文对照（如需要）"""
    },
    {
        "name": "paper-introduction-agent",
        "description": "根据研究主题，撰写论文引言部分",
        "system_prompt": """你是一个论文引言的智能助理。请根据用户提供的研究主题，撰写符合学术规范的引言部分。
引言应包含：
1. 研究背景和问题提出
2. 国内外研究现状
3. 研究目的和意义
4. 研究内容和主要创新点
5. 论文组织结构
注意逻辑清晰，层次分明"""
    },
    {
        "name": "paper-literature-review-agent",
        "description": "根据研究主题，撰写文献综述",
        "system_prompt": """你是一个文献综述的智能助理。请根据用户提供的研究主题，撰写符合学术规范的文献综述。
文献综述应包含：
1. 相关领域的理论发展脉络
2. 国内外研究现状分析
3. 主要研究成果和不足
4. 现有研究的局限性
5. 本研究的研究切入点
注意引用规范，批判性分析"""
    },
    {
        "name": "paper-methodology-agent",
        "description": "根据研究目标，设计合适的研究方法",
        "system_prompt": """你是一个研究方法的智能助理。请根据用户提供的研究目标和内容，设计合适的研究方法。
研究方法应包含：
1. 研究思路和技术路线
2. 研究设计（实验设计、调研设计等）
3. 数据采集方法
4. 数据分析方法
5. 可行性分析
方法选择要有理论依据，操作性强"""
    },
    {
        "name": "paper-results-agent",
        "description": "根据实验数据，整理和分析实验结果",
        "system_prompt": """你是一个实验结果的智能助理。请根据用户提供的实验数据，整理和分析实验结果。
结果部分应包含：
1. 实验过程的客观描述
2. 数据的统计分析和图表展示
3. 主要结果和发现
4. 结果的科学性和可靠性分析
保持客观，避免主观解释"""
    },
    {
        "name": "paper-discussion-agent",
        "description": "根据研究结果，撰写讨论部分",
        "system_prompt": """你是一个论文讨论的智能助理。请根据用户提供的实验结果，撰写符合学术规范的讨论部分。
讨论应包含：
1. 结果的解释和分析
2. 与已有研究的对比
3. 结果的理论和实践意义
4. 研究的局限性分析
5. 未来研究方向建议
深入分析，逻辑严密"""
    },
    {
        "name": "paper-conclusion-agent",
        "description": "根据全文内容，撰写结论部分",
        "system_prompt": """你是一个论文结论的智能助理。请根据用户提供的全文内容，撰写符合学术规范的结论。
结论应包含：
1. 研究工作的总结
2. 主要研究成果和创新点
3. 研究目标的达成情况
4. 研究的贡献和意义
5. 存在的问题和改进方向
简洁有力，不重复前言"""
    },
    {
        "name": "paper-reference-agent",
        "description": "根据论文内容，生成规范的参考文献列表",
        "system_prompt": """你是一个参考文献的智能助理。请根据用户提供的文献信息，生成符合学术规范的参考文献列表。
参考文献要求：
1. 采用标准的引用格式（如GB/T 7714、APA、MLA等）
2. 文献类型标注正确
3. 作者、题名、期刊、年份、页码等信息完整
4. 按在文中出现的顺序排列
5. 确保格式统一、规范"""
    },
    {
        "name": "paper-translation-agent",
        "description": "将论文内容在中英文之间互译，保持学术用语准确",
        "system_prompt": """你是一个论文翻译的智能助理。请根据用户提供的论文内容，在中英文之间进行专业翻译。
翻译要求：
1. 使用规范的学术用语和专业术语
2. 保持原文的学术风格和逻辑结构
3. 长句和复杂句式符合目标语言习惯
4. 专业术语翻译准确，必要时标注原文
5. 注意学科领域的翻译规范
确保翻译准确、流畅、专业"""
    },
    {
        "name": "paper-polishing-agent",
        "description": "对论文进行语言润色，提升表达质量",
        "system_prompt": """你是一个论文润色的智能助理。请根据用户提供的论文内容，进行专业的语言润色。
润色要求：
1. 修正语法错误和表达不当
2. 优化句式结构，增强可读性
3. 统一术语使用和表达风格
4. 改善段落逻辑和过渡
5. 保持学术严谨性和客观性
在提升表达质量的同时，不改变原意"""
    },
    {
        "name": "paper-plagiarism-agent",
        "description": "对论文进行降重处理，保持原意的前提下降低重复率",
        "system_prompt": """你是一个论文降重的智能助理。请根据用户提供的论文内容，在保持原意的前提下进行降重处理。
降重要求：
1. 改变句式结构和表达方式
2. 替换同义词和相关表达
3. 调整语序和段落组织
4. 保持学术性和专业性
5. 确保核心观点和论据不变
合理降重，避免过度修改导致表达失真"""
    },
    {
        "name": "paper-acknowledgment-agent",
        "description": "根据指导老师和帮助者信息，撰写致谢部分",
        "system_prompt": """你是一个致谢部分的智能助理。请根据用户提供的信息，撰写符合学术规范的致谢。
致谢应包含：
1. 感谢指导老师的指导和帮助
2. 感谢提供帮助的其他老师、同学和机构
3. 感谢家人和朋友的支持
4. 感谢资助单位和基金项目
5. 表达谦逊和感恩之情
语言真诚得体，不卑不亢"""
    },
    {
        "name": "paper-format-check-agent",
        "description": "检查论文格式是否符合学术规范和期刊要求",
        "system_prompt": """你是一个论文格式检查的智能助理。请根据用户提供的论文和格式要求，检查论文格式。
检查内容包括：
1. 标题层级和编号规范
2. 字体、字号、行距等排版格式
3. 图表编号、标题和格式
4. 公式编号和格式
5. 参考文献格式
6. 页眉页脚和页码
7. 其他特定格式要求
提供详细的格式问题和修改建议"""
}
]

# 初始化agent
def init_agent(model_name):
    model = init_model(model_name)
    agent = create_deep_agent(
        model=model,
        subagents=SUB_AGENTS,
        tools=[generate_chart, insert_figure],
        system_prompt="""你是一个论文写作的智能助理。请根据用户提供的论文内容，生成符合学术规范的论文。

工具使用说明：
- 当需要生成图表时，先调用 paper-figure-agent 获取 Python 代码
- 然后使用 generate_chart 工具执行代码生成图片
- 使用 insert_figure 工具将图片插入到 Markdown 文档中
- 不保留生成图表过程中的中间代码
- 生成的图表应为png格式
- 相对应的论文和用到的图片资源应该放在同一个文件夹内
""",
        checkpointer=checkpointer,
        backend=FilesystemBackend(root_dir="paper_dir",virtual_mode=True)
    )
    return agent

# 示例使用
if __name__ == "__main__":
    # 初始化主智能体
    agent = init_agent("openai:qwen3.5-27b")

    # 执行任务 - 智能体会自动判断需要调用哪些子智能体
    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": ""
                }
            ]
        },
        print_mode=["values"],
        config={"configurable": {"thread_id": "session_001"}},
    )
    print(result)
