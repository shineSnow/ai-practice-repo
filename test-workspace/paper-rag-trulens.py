import asyncio
import logging
import os
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from uvicorn import run

from langchain_community.chat_models import ChatTongyi
from langchain_core.tracers import ConsoleCallbackHandler
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, Settings, StorageContext, load_index_from_storage, \
    Response
from llama_index.core.base.response.schema import StreamingResponse
from llama_index.core.callbacks import CBEventType, EventPayload, CallbackManager, LlamaDebugHandler
from llama_index.core.evaluation import ResponseEvaluator, BatchEvalRunner, FaithfulnessEvaluator, RelevancyEvaluator
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.deepseek import DeepSeek
from trulens_eval import Feedback, Tru, TruLlama, Select, feedback
from trulens_eval.feedback.provider.openai import OpenAI

import phoenix as px
from llama_index.core import set_global_handler

# 启动本地 Phoenix UI
# session = px.launch_app()
# # 设置 LlamaIndex 全局回调为 arize_phoenix
# set_global_handler("arize_phoenix")

# 初始化 Trulens
tru = Tru()

# 设置日志输出级别为 DEBUG
# logging.basicConfig(stream=sys.stdout, level=logging.DEBUG)
# logging.getLogger().addHandler(logging.StreamHandler(stream=sys.stdout))

Settings.llm = DeepSeek(model="deepseek-chat",temperature=1)
Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-zh-v1.5")

paper_vector_store_path = Path("../rag-project/china-40-vector-store")
paper_vector_store_index = "china-40-vector-index"
index = None

if  not Path(paper_vector_store_path).exists():

    documents = SimpleDirectoryReader(input_dir="../rag-project/data").load_data()
    index = VectorStoreIndex.from_documents(documents,show_progress=True,transformations=[SentenceSplitter(chunk_size=1024,chunk_overlap=150)])
    index.set_index_id(paper_vector_store_index)
    index.storage_context.persist(persist_dir=paper_vector_store_path)
else:
    storage_context = StorageContext.from_defaults(persist_dir=str(paper_vector_store_path))
    index = load_index_from_storage(storage_context=storage_context, index_id=paper_vector_store_index)

# 创建查询引擎
query_engine = index.as_query_engine(similarity_top_k=10)

# 设置 Trulens 反馈指标
provider = OpenAI(model_engine="glm-5",api_key=os.getenv("DASHSCOPE_API_KEY"),base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")

# 1. 相关性评估 - 检查回答是否与查询相关
f_relevance = Feedback(
    provider.relevance_with_cot_reasons,
    name="Answer Relevance"
).on_input_output()

# 2. 忠实度评估 - 检查回答是否基于提供的上下文
f_faithfulness = Feedback(
    provider.faithfulness_with_cot_reasons,
    name="Faithfulness"
).on(Select.RecordCalls.retrieve.recs.context).on_output()

# 3. 上下文相关性 - 检查检索到的上下文是否与查询相关
f_context_relevance = Feedback(
    provider.context_relevance_with_cot_reasons,
    name="Context Relevance"
).on_input().on(Select.RecordCalls.retrieve.recs.context)

# 创建 Trulens 包装的查询引擎
tru_query_engine = TruLlama(
    query_engine,
    app_id="paper_rag_system",
    feedbacks=[f_relevance, f_faithfulness, f_context_relevance]
)

# FastAPI 应用
app = FastAPI(title="论文查询服务（Trulens集成）", description="基于 LlamaIndex 的文档问答服务，支持 Trulens 追踪和评估")

class QueryRequest(BaseModel):
    query: str
    similarity_top_k: Optional[int] = 10
    enable_trulens: Optional[bool] = True

class QueryResponse(BaseModel):
    answer: str
    source_nodes: list[dict]
    trulens_record_id: Optional[str] = None

@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    try:
        # 使用 Trulens 包装的查询引擎
        if request.enable_trulens:
            with tru_query_engine as recording:
                response = recording.query(request.query)
                record_id = recording.get()
        else:
            response = query_engine.query(request.query)
            record_id = None

        source_nodes = [
            {
                "content": node.node.get_content(),
                "metadata": node.node.metadata,
                "score": node.score
            }
            for node in response.source_nodes
        ]

        return QueryResponse(
            answer=str(response),
            source_nodes=source_nodes,
            trulens_record_id=record_id
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    return {
        "message": "论文查询服务已启动",
        "docs": "/docs",
        "trulens_dashboard": "启动 trulens-dashboard 查看详细评估报告"
    }

@app.post("/batch_evaluate")
async def batch_evaluate(queries: list[str]):
    """批量评估查询"""
    try:
        results = []
        for query in queries:
            with tru_query_engine as recording:
                response = recording.query(query)
                record_id = recording.get()
                results.append({
                    "query": query,
                    "answer": str(response),
                    "trulens_record_id": record_id
                })
        return {"message": "批量评估完成", "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    print("=" * 50)
    print("论文查询服务（Trulens集成版）")
    print("=" * 50)
    print("\n使用方法：")
    print("1. 访问 http://localhost:8000/docs 查看API文档")
    print("2. 启动 Trulens Dashboard: trulens-dashboard")
    print("3. 访问 Phoenix UI: 查看详细的调用链路")
    print("=" * 50)
    
    run(app, host="0.0.0.0", port=8000)
