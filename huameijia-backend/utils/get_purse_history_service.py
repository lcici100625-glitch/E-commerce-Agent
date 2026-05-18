import mysql.connector
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_purse_history_service(phone_number, db_pool):
    """获取用户的购买历史记录"""
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True) as cursor:
                cursor.execute("""
                    SELECT
                        f.PID,
                        f.commodity_name,
                        f.flower_name,
                        f.price,
                        f.recipient,
                        f.occasion,
                        f.image,
                        p.status
                    FROM
                        flower_info f
                    JOIN
                        purse_history p
                    ON
                        f.PID = p.PID
                    WHERE
                        p.phone_number = %s
                    ORDER BY
                        p.create_at DESC
                    """, 
                    (phone_number,)
                )
                
                results = cursor.fetchall()
                
                for item in results:
                    item['price'] = float(item['price'])
                
                return results
        
    except mysql.connector.Error as e:
        logger.error(f"数据库 purse_history 和 flower_info 查询失败: - phone_number: {phone_number}, error: {e}")
        raise
    