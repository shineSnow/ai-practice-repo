import os
from llama_index.core import set_global_handler
from phoenix.evals import OpenAIModel
import phoenix as px
from phoenix.otel import register


class PhoenixEvaluator:
    def __init__(self):
        self.eval_model = OpenAIModel(
            model="deepseek-chat",
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com/v1"
        )
        # 初始化Phoenix
        self.px_client = px.Client()
        # 启动本地 Phoenix UI
        self.session = px.launch_app()
        tracer_provider = register(
            project_name="paper-rag",
            auto_instrument=True
        )

    def init_phoenix_evaluator(self):
        # 设置 LlamaIndex 全局回调为 arize_phoenix
        set_global_handler("arize_phoenix")

    def init_retriever_evaluator(self):
        pass

    def init_response_evaluator(self):
        pass
