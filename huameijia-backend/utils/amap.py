from dotenv import load_dotenv
import requests
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path)

def process_address_and_order_info(phone_number, chat_id, db_pool):
    """
    输入地址信息，返回包含经度、纬度、省份、城市、区县的字典变量。
    
    Args:
        address (str): 地址信息
        api_key (str): 高德地图 API 的密钥
    
    Returns:
        dict: 包含经度、纬度、省份、城市、区县的字典
    """

    order_dict = load_order_info(phone_number, chat_id, db_pool)

    url = "https://restapi.amap.com/v3/geocode/geo"
    params = {
        "key": os.getenv("AMAP_API_KEY"),
        "address": order_dict.get('address', ''),
    }

    try:
        response = requests.get(url, params=params)
        data = response.json()
        
        if data["status"] == "1" and int(data["count"]) > 0:
            geocode = data["geocodes"][0]
            location = geocode["location"].split(",")
            province = geocode.get("province", "")
            city = geocode.get("city", "")
            district = geocode.get("district", "")
            
            address_dict = {
                "lng": float(location[0]),
                "lat": float(location[1]),
                "province": province,
                "city": city,
                "area": district,
            }

            result_dict = {**order_dict, **address_dict}

            return result_dict
        else:
            logger.error(f"未找到地址信息: {data['info']}")
            return None
    except Exception as e:
        logger.error(f"请求失败: {e}")
        return None

def load_order_info(phone_number, chat_id, db_pool):
    """获取订单信息"""
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("""
                    SELECT PID, recipient, recipient_phone_number, address, time, card_content
                    FROM `order`
                    WHERE phone_number = %s AND chat_id = %s
                    """,
                    (phone_number, chat_id)
                )
                result = cursor.fetchone()
                        
        id = result.get('PID', '')
        name = result.get('recipient', '')
        mobile = result.get('recipient_phone_number', '')
        address = result.get('address', '')
        time = result.get('time', '')
        liuyan = result.get('card_content', '无')
        
        return {
            'id': id,
            'name': name,
            'mobile': mobile,
            'address': address,
            'time': time,
            'liuyan': liuyan
        }
        
    except Exception as e:
        logger.error(f"获取订单信息异常: {e}")
        raise
