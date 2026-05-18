from middleware.embedding_model import EmbeddingModel
import os
import json
import logging
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error

dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

labels=[
    "打招呼",
    "花的信息、选花建议、购买指南", 
    "快递的配送进度",
    "售后服务"
]

# MySQL配置
MYSQL_CONFIG = {
    'host': os.getenv('MYSQL_HOST', 'localhost'),
    'port': os.getenv('MYSQL_PORT', 3306),
    'user': os.getenv('MYSQL_USER', 'root'),
    'password': os.getenv('MYSQL_PASSWORD', '123456'),
    'database': os.getenv('CATEGORIES_DATABASE', 'flower_intent_categories')
}

class CategoryEmbedding:
    def __init__(self):
        # 连接MySQL
        self.conn = None
        try:
            self.conn = mysql.connector.connect(**MYSQL_CONFIG)
            logger.info(f"✅ MySQL连接成功，配置信息：{ {k: '***' if k == 'password' else v for k, v in MYSQL_CONFIG.items()} }")
        except Error as e:
            logger.error(f"MySQL连接失败，当前配置：host={MYSQL_CONFIG['host']}, user={MYSQL_CONFIG['user']}, 错误详情：{str(e)}")
            raise

    def embed_labels(self):
        """将问题类别的嵌入存储到MySQL"""
        cursor = self.conn.cursor()
        
        try:
            # 清空旧数据
            cursor.execute("DELETE FROM category_embeddings")
            
            for label in labels:
                # 生成问题类别的嵌入
                logger.info(f"正在处理标签：{label}")
                embedding = EmbeddingModel.get_instance().embed_query(label)
                
                # 将嵌入插入数据库
                insert_query = """
                INSERT INTO category_embeddings (label, embedding)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE embedding=VALUES(embedding)
                """
                cursor.execute(insert_query, (label, json.dumps(embedding)))

            # 提交事务
            self.conn.commit()
            logger.info(f"✅ 成功插入/更新 {len(labels)} 条标签数据")

        except Error as e:
            self.conn.rollback()
            logger.info(f"数据库操作失败：{e}")
            raise
        finally:
            cursor.execute("SELECT COUNT(*) FROM category_embeddings")
            count = cursor.fetchone()[0]
            logger.info(f"验证数据：当前表中存在 {count} 条记录")
            cursor.close()
            cursor.close()

def main():
    category_embedding = CategoryEmbedding()
    category_embedding.embed_labels()
    if category_embedding.conn:
        category_embedding.conn.close()
        
if __name__ == "__main__":
    main()
