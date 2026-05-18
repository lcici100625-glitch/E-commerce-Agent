from utils.amap import process_address_and_order_info
from utils.maintain_chat_history import save_one_to_chat_history

from dotenv import load_dotenv
from io import BytesIO
import mysql.connector
import requests
import logging
import base64
import qrcode
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path)

def submit_order(phone_number, chat_id, db_pool):
    save_one_to_chat_history(phone_number, chat_id, db_pool, "user", "对")
    
    order_dict = process_address_and_order_info(phone_number, chat_id, db_pool)
    
    url = "https://xcx.xiangbinmeigui.com/api/coze/AddTrade"
    headers = {
        "key": "asdfkhRhldf567457Gfkl94jskle9ekddd"
    }

    try:
        response = requests.post(url, headers=headers, json=order_dict)

        if response.status_code == 200:
            result = response.json()

            guid = result.get("guid")
                        
            payment_link = "https://xcx.xiangbinmeigui.com/pp?guid=" + guid
            amount = result.get("amount")

            # 生成支付二维码
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(payment_link)
            qr.make(fit=True)

            img = qr.make_image(fill_color="black", back_color="white")

            # 将二维码图片转换为 base64 格式
            buffered = BytesIO()
            img.save(buffered, format="PNG")
            qr_code_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")

            return {
                "qr_code_base64": qr_code_base64,
                "guid": guid,
                "amount": amount
            }
        else:
            logger.error(f"请求订单接口失败，状态码: {response.status_code}，响应内容：{response.text}")
            return None
    except Exception as e:
        logger.error(f"请求异常: {e}")
        return None
    
def del_order(phone_number, chat_id, db_pool):
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("""
                    INSERT INTO `chat_history`
                        (role, content, phone_number, chat_id)
                    VALUES
                        (%s, %s, %s, %s)
                    """,
                    ("user", "不对", phone_number, chat_id)
                )
                conn.commit()
                
                cursor.execute("""
                    UPDATE `order`
                    SET recipient = NULL,
                        recipient_phone_number = NULL,
                        address = NULL,
                        time = NULL,
                        need_card = NULL,
                        card_content = NULL
                    WHERE phone_number = %s AND chat_id = %s
                    """, 
                    (phone_number, chat_id)
                )
                conn.commit()
        return True
    except mysql.connector.Error as e:
        logger.error(f"删除数据表失败: - phone_number: {phone_number}, chat_id: {chat_id}, error: {e}")
        if conn:
            conn.rollback()
        return False
            
def is_flower_info_list(phone_number, chat_id, db_pool):
    """当用户表示选择鲜花时，先验证鲜花信息列表是否存在"""
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("""
                    SELECT flower_info_list
                    FROM `order`
                    WHERE phone_number = %s AND chat_id = %s
                    """,
                    (phone_number, chat_id)
                )
                result = cursor.fetchone()
        if result:
            return True
        return False
    except mysql.connector.Error as e:
        logger.error(f"删除数据表失败: - phone_number: {phone_number}, chat_id: {chat_id}, error: {e}")
        if conn:
            conn.rollback()
        return False
