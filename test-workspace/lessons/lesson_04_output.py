"""
Lesson 4: Skill 的输出处理
学习目标:
1. 理解结构化输出设计
2. 掌握流式输出实现
3. 学习错误信息格式化
4. 实现多格式输出支持
"""

from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime
import json
from dataclasses import dataclass


# ========== 结构化输出模型 ==========

class StockInfo(BaseModel):
    """股票信息"""
    symbol: str = Field(description="股票代码")
    name: str = Field(description="公司名称")
    price: float = Field(description="当前价格")
    change: float = Field(description="涨跌额")
    change_percent: float = Field(description="涨跌幅")
    volume: int = Field(description="成交量")
    market_cap: float = Field(description="市值")


class StockRecommendation(BaseModel):
    """股票推荐结果"""
    stock: StockInfo = Field(description="股票信息")
    recommendation: str = Field(description="推荐：买入/持有/卖出")
    reason: str = Field(description="推荐理由")
    target_price: float = Field(description="目标价格")
    risk_level: str = Field(description="风险等级")


# ========== 结构化输出 Skill ==========

@tool
def analyze_stock(symbol: str) -> StockRecommendation:
    """
    分析股票并返回结构化推荐
    
    Args:
        symbol: 股票代码
    
    Returns:
        股票推荐结果
    """
    # 模拟股票数据
    stock_data = {
        "AAPL": {"name": "苹果公司", "price": 178.50, "change": 2.30, "change_percent": 1.30},
        "GOOGL": {"name": "谷歌", "price": 142.80, "change": -1.20, "change_percent": -0.83},
        "TSLA": {"name": "特斯拉", "price": 245.60, "change": 5.40, "change_percent": 2.25}
    }
    
    if symbol.upper() not in stock_data:
        raise ValueError(f"未找到股票 {symbol}")
    
    data = stock_data[symbol.upper()]
    
    stock_info = StockInfo(
        symbol=symbol.upper(),
        name=data["name"],
        price=data["price"],
        change=data["change"],
        change_percent=data["change_percent"],
        volume=1000000,
        market_cap=data["price"] * 1000000000
    )
    
    # 根据涨跌给出推荐
    if data["change_percent"] > 0:
        recommendation = "买入"
        reason = "股价上涨趋势明显，技术面良好"
        target_price = data["price"] * 1.10
        risk_level = "中等"
    else:
        recommendation = "持有"
        reason = "股价回调，建议观望"
        target_price = data["price"] * 0.95
        risk_level = "低"
    
    return StockRecommendation(
        stock=stock_info,
        recommendation=recommendation,
        reason=reason,
        target_price=target_price,
        risk_level=risk_level
    )


# ========== 格式化输出器 ==========

class OutputFormatter:
    """输出格式化器"""
    
    @staticmethod
    def to_markdown(recommendation: StockRecommendation) -> str:
        """转换为 Markdown 格式"""
        stock = recommendation.stock
        
        md = f"""
# {stock.name} ({stock.symbol}) 分析报告

## 基本信息
- **当前价格**: ¥{stock.price:.2f}
- **涨跌额**: ¥{stock.change:+.2f}
- **涨跌幅**: {stock.change_percent:+.2f}%
- **成交量**: {stock.volume:,}
- **市值**: ¥{stock.market_cap:,.0f}

## 推荐信息
- **推荐**: {recommendation.recommendation}
- **目标价格**: ¥{recommendation.target_price:.2f}
- **风险等级**: {recommendation.risk_level}

## 推荐理由
{recommendation.reason}
"""
        return md
    
    @staticmethod
    def to_json(recommendation: StockRecommendation) -> str:
        """转换为 JSON 格式"""
        return json.dumps(recommendation.dict(), indent=2, ensure_ascii=False)
    
    @staticmethod
    def to_table(recommendation: StockRecommendation) -> str:
        """转换为表格格式"""
        stock = recommendation.stock
        
        table = f"""
┌─────────────────────────────────────────────────────────┐
│  {stock.name} ({stock.symbol}) 分析报告                     │
└─────────────────────────────────────────────────────────┘

┌────────────┬──────────────────────────────────────┐
│ 指标        │ 数值                                   │
├────────────┼──────────────────────────────────────┤
│ 当前价格    │ ¥{stock.price:.2f}                     │
│ 涨跌额      │ ¥{stock.change:+.2f}                  │
│ 涨跌幅      │ {stock.change_percent:+.2f}%          │
│ 成交量      │ {stock.volume:,}                      │
│ 市值        │ ¥{stock.market_cap:,.0f}              │
├────────────┼──────────────────────────────────────┤
│ 推荐操作    │ {recommendation.recommendation}         │
│ 目标价格    │ ¥{recommendation.target_price:.2f}      │
│ 风险等级    │ {recommendation.risk_level}             │
├────────────┼──────────────────────────────────────┤
│ 推荐理由    │                                      │
└────────────┴──────────────────────────────────────┘
  {recommendation.reason}
"""
        return table
    
    @staticmethod
    def to_html(recommendation: StockRecommendation) -> str:
        """转换为 HTML 格式"""
        stock = recommendation.stock
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; }}
        .stock-report {{ border: 1px solid #ddd; padding: 20px; max-width: 600px; }}
        .info-table {{ width: 100%; border-collapse: collapse; }}
        .info-table th, .info-table td {{ padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }}
        .recommendation {{ background-color: #f0f0f0; padding: 10px; margin-top: 20px; }}
    </style>
</head>
<body>
    <div class="stock-report">
        <h2>{stock.name} ({stock.symbol}) 分析报告</h2>
        
        <table class="info-table">
            <tr><th>当前价格</th><td>¥{stock.price:.2f}</td></tr>
            <tr><th>涨跌额</th><td>¥{stock.change:+.2f}</td></tr>
            <tr><th>涨跌幅</th><td>{stock.change_percent:+.2f}%</td></tr>
            <tr><th>成交量</th><td>{stock.volume:,}</td></tr>
            <tr><th>市值</th><td>¥{stock.market_cap:,.0f}</td></tr>
        </table>
        
        <div class="recommendation">
            <h3>推荐信息</h3>
            <p><strong>推荐操作:</strong> {recommendation.recommendation}</p>
            <p><strong>目标价格:</strong> ¥{recommendation.target_price:.2f}</p>
            <p><strong>风险等级:</strong> {recommendation.risk_level}</p>
            <p><strong>推荐理由:</strong> {recommendation.reason}</p>
        </div>
    </div>
</body>
</html>
"""
        return html


# ========== 流式输出 Skill ==========

@tool
def generate_article_stream(topic: str):
    """
    流式生成文章
    
    Args:
        topic: 文章主题
    
    Yields:
        文章片段
    """
    article_parts = [
        f"# 关于{topic}的分析\n\n",
        f"## 引言\n\n",
        f"{topic}是一个非常重要的话题，它涉及到多个方面。在本文中，我们将深入探讨这个主题的各个方面。\n\n",
        f"## 核心观点\n\n",
        f"首先，{topic}的核心在于理解其本质。我们需要从多个角度来分析这个问题。\n\n",
        f"## 实际应用\n\n",
        f"在实际应用中，{topic}展现出强大的潜力。通过合理的策略和方法，我们可以更好地利用它。\n\n",
        f"## 总结\n\n",
        f"综上所述，{topic}值得我们深入研究和实践。希望本文能够为您提供有价值的参考。\n"
    ]
    
    for part in article_parts:
        yield part


# ========== 错误处理 Skill ==========

class ErrorResponse(BaseModel):
    """标准错误响应"""
    success: bool = Field(default=False)
    error_code: str = Field(description="错误代码")
    error_message: str = Field(description="错误信息")
    details: Optional[str] = Field(default=None, description="详细说明")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


@tool
def safe_divide(a: float, b: float) -> str:
    """
    安全的除法运算，带错误处理
    
    Args:
        a: 被除数
        b: 除数
    
    Returns:
        结果或错误信息
    """
    try:
        if b == 0:
            raise ZeroDivisionError("除数不能为零")
        
        result = a / b
        success_response = {
            "success": True,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        return json.dumps(success_response, ensure_ascii=False, indent=2)
    
    except Exception as e:
        error_response = ErrorResponse(
            error_code="DIVISION_ERROR",
            error_message=str(e),
            details=f"尝试计算 {a} / {b} 时发生错误"
        )
        return json.dumps(error_response.dict(), ensure_ascii=False, indent=2)


# ========== 使用示例 ==========

def example_1_structured_output():
    """示例 1: 结构化输出"""
    print("\n" + "="*60)
    print("示例 1: 结构化输出")
    print("="*60)
    
    result = analyze_stock.invoke({"symbol": "AAPL"})
    
    print("\n原始数据:")
    print(result.json(indent=2, ensure_ascii=False))


def example_2_output_formats():
    """示例 2: 多种输出格式"""
    print("\n" + "="*60)
    print("示例 2: 多种输出格式")
    print("="*60)
    
    result = analyze_stock.invoke({"symbol": "TSLA"})
    
    formatter = OutputFormatter()
    
    print("\nMarkdown 格式:")
    print(formatter.to_markdown(result))
    
    print("\n" + "="*60)
    print("\nJSON 格式:")
    print(formatter.to_json(result))
    
    print("\n" + "="*60)
    print("\n表格格式:")
    print(formatter.to_table(result))


def example_3_stream_output():
    """示例 3: 流式输出"""
    print("\n" + "="*60)
    print("示例 3: 流式输出")
    print("="*60)
    
    print("\n开始流式生成文章...\n")
    
    topic = "人工智能"
    for chunk in generate_article_stream.invoke({"topic": topic}):
        print(chunk, end='', flush=True)
    
    print("\n\n流式生成完成！")


def example_4_error_handling():
    """示例 4: 错误处理"""
    print("\n" + "="*60)
    print("示例 4: 错误处理")
    print("="*60)
    
    # 正常情况
    print("\n正常计算:")
    result1 = safe_divide.invoke({"a": 10, "b": 2})
    print(result1)
    
    # 错误情况
    print("\n除数为零:")
    result2 = safe_divide.invoke({"a": 10, "b": 0})
    print(result2)


# ========== 主函数 ==========

def main():
    """运行所有示例"""
    print("\n" + "🎓".center(60, "="))
    print("Lesson 4: Skill 的输出处理".center(60))
    print("".center(60, "="))
    
    # 运行示例
    example_1_structured_output()
    example_2_output_formats()
    example_3_stream_output()
    example_4_error_handling()
    
    print("\n" + "="*60)
    print("🎉 课程完成！")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
