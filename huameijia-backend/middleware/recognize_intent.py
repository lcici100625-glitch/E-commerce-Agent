# encoding=utf-8
# from strategy_impl.greeting_processor import 
from strategy_impl.flower_processor import KeepAsk
# from strategy_impl.delivery_processor import 
# from strategy_impl.after_sales_processor import 
# from strategy_impl.others_processor import 

from utils.embedding_model import EmbeddingModel
from utils.category_cache import CategoryCache
import numpy as np
import logging
from types import GeneratorType
from fastapi.responses import StreamingResponse, JSONResponse

# 日志配置
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 预加载类别向量到内存
category_cache = CategoryCache()

class RecognizeIntent:    
    def __init__(self):
        self.purpose: str = ''

    def input_to_purpose(self, user_input):
        """意图识别/问题分类"""
        try:
        # 生成用户输入的嵌入
            user_input_embedding = EmbeddingModel().get_instance().embed_query(user_input)
            user_input_vec = np.array(user_input_embedding, dtype=np.float32)

            # 计算与所有问题分类的余弦相似度
            similarities = []
            for category_vec in category_cache.embeddings:
                cosine_sim = np.dot(user_input_vec, category_vec) / (
                    np.linalg.norm(user_input_vec) * np.linalg.norm(category_vec)
                )
                similarities.append(cosine_sim)

            # 获取相似度最高的问题类别
            sorted_indexs = np.argsort(similarities)[::-1]  # 降序排序的索引
            # result_categories = []
            # for idx in sorted_indexs:
            #     if similarities[idx] > 0.6:
            #         result_categories.append(category_cache.labels[idx])
            # return result_categories
            
            max_index = sorted_indexs[0]
            if similarities[max_index] > 0.5:
                self.purpose = category_cache.labels[max_index]
            else:
                self.purpose = "其他问题"

            print(self.purpose)

        except Exception as e:
            logger.error(f"类别查询失败：{e}")
            raise

    def purpose_to_strategy(self, user_input, phone_number):
        """处理多轮问答"""
        try:
            # 意图识别
            # self.input_to_purpose(user_input)
            
            # 获取 意图 对应的 处理策略
            self.purpose = '花的信息、选花建议、购买指南'
            if self.purpose == '花的信息、选花建议、购买指南':
                keep_ask = KeepAsk(user_input, phone_number)
                result = keep_ask.main()

                # 处理流式响应
                if isinstance(result, GeneratorType):
                    logger.info("检测到生成器类型响应")
                    return StreamingResponse(
                        content=result,
                        media_type="application/x-ndjson",
                        headers={
                            "X-Streaming": "true",
                            "Content-Type": "application/x-ndjson"
                        }
                    )

                return {"answer": result} if isinstance(result, str) else result
            else:
                return {"answer": "暂时不支持该问题类型"}
        except Exception as e:
            logger.error(f"处理策略失败: {str(e)}")
            return JSONResponse(
                content={"error": str(e)},
                status_code=500
            )