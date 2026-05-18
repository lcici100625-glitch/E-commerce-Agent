import mysql.connector
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def match_series_to_flower(db_pool, series):
    """根据系列名称 获取对应的 鲜花信息"""
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("""
                    SELECT commodity_name, flower_name, price, recipient, occasion, image
                    FROM `flower_info`
                    WHERE occasion LIKE %s
                    """,
                    (f"%{series}%",)
                )
                result = cursor.fetchall()
                return result
    except Exception as e:
        logger.error(f"数据表 flower_info 查询失败: series: {series}, error: {e}")
        if conn:
            conn.rollback()
        raise
    