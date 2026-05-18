from typing import Optional, List
import os
import json
from openai import OpenAI
import numpy as np
import logging
from tenacity import retry, stop_after_attempt, wait_exponential
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path)

class EmbeddingAPI:
    def __init__(self, api_key, base_url, model_name: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name
        
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def embed_query(self, text: str) -> List[float]:
        """获取文本嵌入向量"""
        try:
            client = OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            
            completion = client.embeddings.create(
                model=self.model_name,
                input=text,
                dimensions=1024,
                encoding_format="float"
            )
            completion_json_str = completion.model_dump_json()
            completion_dict = json.loads(completion_json_str)
            embedding = completion_dict["data"][0]["embedding"]
            normalized_vector = self.normalize_vector(embedding)
            
            return normalized_vector
        
        except Exception as e:
            logger.error(f"Embedding API 调用失败: {str(e)}")
            raise

    def normalize_vector(self, vector):
        """归一化"""
        # 列表 -> numpy 数组
        vector = np.array(vector, dtype=float)
        norm = np.linalg.norm(vector)
        if norm == 0:
            return [float(x) for x in vector.tolist()]
        
        # numpy 数组 -> python列表
        normalized = (vector / norm).tolist()
        return [float(x) for x in normalized]


class EmbeddingModel:
    _instance: Optional[EmbeddingAPI] = None

    @classmethod
    def get_instance(cls) -> EmbeddingAPI:
        """获取嵌入模型单例"""
        if cls._instance is None:
            api_key = os.getenv("EMBEDDING_API_KEY")
            base_url = os.getenv("EMBEDDING_BASE_URL")
            model_name = os.getenv("EMBEDDING_MODEL_NAME")
            cls._instance = EmbeddingAPI(api_key, base_url, model_name)
        return cls._instance

    @classmethod
    def cleanup(cls) -> None:
        """清理嵌入模型（如果需要）"""
        cls._instance = None
