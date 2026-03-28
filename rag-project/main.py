import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from phoenix.evals.metrics import CorrectnessEvaluator
from pydantic import BaseModel
from uvicorn import run

from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, Settings, StorageContext, load_index_from_storage, \
    Response
from llama_index.core.base.response.schema import StreamingResponse
from llama_index.core.evaluation import ResponseEvaluator
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.deepseek import DeepSeek
from llama_index.core import set_global_handler
from phoenix.evals.llm import LLM
from phoenix.session.evaluation import get_retrieved_documents
from phoenix.evals import (
    RelevanceEvaluator,
    OpenAIModel,
    run_evals,
)
from phoenix.session.evaluation import get_qa_with_reference
from phoenix.evals import (
    HallucinationEvaluator,
    QAEvaluator,
    OpenAIModel,
    run_evals,
)
# 5. 将评估结果记录回 Phoenix
from phoenix.trace import DocumentEvaluations

# eval_model = DeepSeek(model="deepseek-chat", temperature=1)
eval_model = OpenAIModel(
    model="deepseek-chat",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com/v1"
)

from phoenix.otel import register

tracer_provider = register(
  project_name="paper-rag",
  auto_instrument=True
)

# 初始化Phoenix
import phoenix as px
# 启动本地 Phoenix UI
px_client = px.Client()
session = px.launch_app()
# 设置 LlamaIndex 全局回调为 arize_phoenix
set_global_handler("arize_phoenix")
# 初始化检索评估器
def init_retriever_evaluator():
    # 1. 从 Phoenix 客户端获取已记录的检索文档数据
    retrieved_documents_df = get_retrieved_documents(px_client)

    # 2. 定义评估模型（使用 GPT-4 或你偏好的模型）
    # eval_model = OpenAIModel(
    #     provider="openai",
    #     model="deepseek-chat",
    #     api_key=os.getenv("DEEPSEEK_API_KEY"),
    #     base_url="https://api.deepseek.com/v1"
    # )

    # 3. 实例化相关性评估器
    relevance_evaluator = RelevanceEvaluator(eval_model)

    # 4. 运行评估
    relevance_results_df = run_evals(
        evaluators=[relevance_evaluator],
        dataframe=retrieved_documents_df,
        provide_explanation=True,  # 让 LLM 给出解释，便于调试
    )[0]  # run_evals 返回一个列表，取第一个结果



    px_client.log_evaluations(
        DocumentEvaluations(dataframe=relevance_results_df, eval_name="relevance")
    )

#
def init_response_evaluator():
    # 1. 从 Phoenix 客户端获取问答对及参考上下文
    qa_with_reference_df = get_qa_with_reference(px_client)

    # 2. 实例化评估器
    qa_evaluator = QAEvaluator(eval_model)
    hallucination_evaluator = HallucinationEvaluator(eval_model)

    # 3. 同时运行两个评估
    qa_correctness_df, hallucination_df = run_evals(
        evaluators=[qa_evaluator, hallucination_evaluator],
        dataframe=qa_with_reference_df,
        provide_explanation=True,
    )

    # 4. 将结果记录回 Phoenix
    from phoenix.trace import SpanEvaluations

    px_client.log_evaluations(
        SpanEvaluations(dataframe=qa_correctness_df, eval_name="Q&A Correctness"),
        SpanEvaluations(dataframe=hallucination_df, eval_name="Hallucination"),
    )


llm = LLM(
    provider="openai",
    model="deepseek-chat",
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com/v1"
)
correctness_eval = CorrectnessEvaluator(llm=llm)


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
Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-zh-v1.5")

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
        init_retriever_evaluator()
        init_response_evaluator()
        return QueryResponse(
            answer=str(response.response),
            source_nodes=source_nodes,
            evaluation=evaluation_result
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    return {"message": "论文查询服务已启动", "docs": "/docs"}

if __name__ == "__main__":
    run(app, host="127.0.0.1", port=8000)