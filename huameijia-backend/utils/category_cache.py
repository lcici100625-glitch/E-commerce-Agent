import mysql.connector
import numpy as np
import logging
import json
import os

# 日志配置
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CategoryCache:
    """预加载类别向量到内存"""
    def __init__(self):
        self.labels = []
        self.embeddings = []
        self.load_from_db()

    def load_from_db(self):
        """从MySQL加载所有标签和向量"""
        try:
            conn = mysql.connector.connect(
                host=os.getenv('MYSQL_HOST', 'localhost'),
                port=os.getenv('MYSQL_PORT', 3306),
                user=os.getenv('MYSQL_USER', 'root'),
                password=os.getenv('MYSQL_PASSWORD', '123456'),
                database=os.getenv('CATEGORIES_DATABASE', 'flower_intent_categories')
            )
            cursor = conn.cursor()
            cursor.execute("SELECT label, embedding FROM category_embeddings")

            self.labels.clear()
            self.embeddings.clear()
            
            for (label, embedding_json) in cursor:
                self.labels.append(label)
                embedding_json = json.loads(embedding_json)
                self.embeddings.append(np.array(embedding_json, dtype=np.float32))
                
            logger.info(f"✅ 已加载 {len(self.labels)} 个标签到内存")

        except Exception as e:
            logger.error(f"标签加载失败：{e}")
            raise
        finally:
            cursor.close()
            conn.close()