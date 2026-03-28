import os
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import FastAPI, HTTPException
from llama_index.embeddings.dashscope import DashScopeTextEmbeddingModels, DashScopeEmbedding
from pydantic import BaseModel

from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, Settings, StorageContext, load_index_from_storage, \
    Response
from llama_index.core.base.response.schema import StreamingResponse
from llama_index.core.evaluation import ResponseEvaluator
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.deepseek import DeepSeek
from trulens.apps.llamaindex import TruLlama
from trulens.core import TruSession, Metric, Selector
from trulens.dashboard import run_dashboard
from trulens.providers.openai import OpenAI


provider = OpenAI(model_engine="deepseek-chat",api_key=os.getenv("DEEPSEEK_API_KEY"),base_url="https://api.deepseek.com/v1")
# Define a groundedness metric
f_groundedness = Metric(
    implementation=provider.groundedness_measure_with_cot_reasons,
    name="Groundedness",
    selectors={
        "source": Selector.select_context(collect_list=True),
        "statement": Selector.select_record_output(),
    },
)

# Question/answer relevance between overall question and answer.
f_answer_relevance = Metric(
    implementation=provider.relevance_with_cot_reasons,
    name="Answer Relevance",
    selectors={
        "prompt": Selector.select_record_input(),
        "response": Selector.select_record_output(),
    },
)

# Context relevance between question and each context chunk.
f_context_relevance = Metric(
    implementation=provider.context_relevance_with_cot_reasons,
    name="Context Relevance",
    selectors={
        "question": Selector.select_record_input(),
        "context": Selector.select_context(collect_list=False),
    },
    agg=np.mean,  # choose a different aggregation method if you wish
)
response_evaluator = ResponseEvaluator(llm=DeepSeek(model="deepseek-chat",temperature=1))

def evaluator_response(*,query:str,target_response: Response | StreamingResponse | None):
    node_list = [node.get_content() for node in target_response.source_nodes]
    eval_result =  response_evaluator.evaluate(
        response=target_response.response,
        contexts=node_list,
        query=query
    )
    # 4. 查看评估结果
    print(f"评估得分: {eval_result.score:.4f}")
    print(f"评估反馈: {eval_result.feedback}")
    print(f"是否符合事实: {eval_result.passing}")

# 设置日志输出级别为 DEBUG
# logging.basicConfig(stream=sys.stdout, level=logging.DEBUG)
# logging.getLogger().addHandler(logging.StreamHandler(stream=sys.stdout))


Settings.llm = DeepSeek(model="deepseek-chat",temperature=1)
Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-zh-v1.5",show_progress_bar=True,cache_folder="embedding-cache")

paper_vector_store_path = Path("china-40-vector-store")
paper_vector_store_index = "china-40-vector-index"
index = None

if  not Path(paper_vector_store_path).exists():

    documents = SimpleDirectoryReader(input_dir="data").load_data()
    index = VectorStoreIndex.from_documents(documents,show_progress=True,transformations=[SentenceSplitter(chunk_size=1024,chunk_overlap=150)])
    index.set_index_id(paper_vector_store_index)
    index.storage_context.persist(persist_dir=paper_vector_store_path)
else:
    storage_context = StorageContext.from_defaults(persist_dir=str(paper_vector_store_path))
    index = load_index_from_storage(storage_context=storage_context, index_id=paper_vector_store_index)

app = FastAPI(title="论文查询服务", description="基于 LlamaIndex 的文档问答服务")


class QueryRequest(BaseModel):
    query: str
    similarity_top_k: Optional[int] = 10
    enable_evaluation: Optional[bool] = False

class QueryResponse(BaseModel):
    answer: str
    source_nodes: list[dict]
    evaluation: Optional[dict] = None

@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    try:
        query_engine = index.as_query_engine(similarity_top_k=request.similarity_top_k)
        response = query_engine.query(request.query)

        # evaluator_response(query=request.query,target_response=response)

        source_nodes = [
            {
                "content": node.node.get_content(),
                "metadata": node.node.metadata,
                "score": node.score
            }
            for node in response.source_nodes
        ]

        evaluation_result = None
        if request.enable_evaluation:
            node_list = [node.get_content() for node in response.source_nodes]
            eval_result = response_evaluator.evaluate(
                response=str(response),
                contexts=node_list,
                query=request.query
            )
            evaluation_result = {
                "score": float(eval_result.score),
                "feedback": eval_result.feedback,
                "passing": eval_result.passing
            }
        return QueryResponse(
            answer=str(response.response),
            source_nodes=source_nodes,
            evaluation=evaluation_result
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    return {"message": "论文查询服务已启动：", "docs": "/docs"}

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000,reload=True)
    from granian import Granian
    from granian.constants import Interfaces

    # Granian(
    #     "main:app",
    #     interface=Interfaces.ASGI,
    #     address="127.0.0.1",
    #     port=8000,
    #     workers=2,
    #     log_level="debug",
    # ).serve()
    # print("服务已启动，请访问 http://127.0.0.1:8000/docs 查看文档")
