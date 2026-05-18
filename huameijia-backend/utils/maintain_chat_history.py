import mysql.connector
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def save_one_to_chat_history(phone_number, chat_id, db_pool, role, content):
    """存储 一条消息 到数据库"""
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("""
                    INSERT INTO `chat_history`
                        (role, content, phone_number, chat_id)
                    VALUES
                        (%s, %s, %s, %s)
                    """,
                    (role, content, phone_number, chat_id)
                )
                conn.commit()
    except mysql.connector.Error as e:
        logger.error(f"数据表 chat_history 插入失败: phone_number: {phone_number}, chat_id: {chat_id}, role: {role}, content: {content}, error: {e}")
        if conn:
            conn.rollback()
        raise
    
def save_many_to_chat_history(phone_number, chat_id, db_pool, message_list):
    """存储 多条消息 到数据库"""
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.executemany("""
                    INSERT INTO `chat_history`
                        (role, content, phone_number, chat_id)
                    VALUES
                        (%s, %s, %s, %s)
                    """,
                    message_list
                )
                conn.commit()
    except Exception as e:
        logger.error(f"数据表 chat_history 插入失败: phone_number: {phone_number}, chat_id: {chat_id}, role: {role}, content: {content}, error: {e}")
        if conn:
            conn.rollback()
        raise
    
def get_chat_history(phone_number, chat_id, db_pool):
    """获取对话历史"""
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("""
                    SELECT role, content
                    FROM `chat_history`
                    WHERE phone_number = %s AND chat_id = %s
                    ORDER BY create_time ASC
                    """,
                    (phone_number, chat_id)
                )
                result = cursor.fetchall()
                return result
    except Exception as e:
        logger.error(f"数据表 chat_history 查询失败: phone_number: {phone_number}, chat_id: {chat_id}, error: {e}")
        if conn:
            conn.rollback()
        raise
    