import os
import redis
import random
import logging
import mysql.connector
from dotenv import load_dotenv
from aliyunsdkcore.client import AcsClient
from aliyunsdkcore.auth.credentials import AccessKeyCredential
from aliyunsdkcore.auth.credentials import StsTokenCredential
from aliyunsdkcore.acs_exception.exceptions import ClientException
from aliyunsdkcore.acs_exception.exceptions import ServerException
from aliyunsdkdysmsapi.request.v20170525.SendSmsRequest import SendSmsRequest

dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

redis_client = redis.Redis(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    password=os.getenv('REDIS_PASSWORD', None),
    db=int(os.getenv('REDIS_DB', 1)),
    decode_responses=True  # 自动解码返回字符串
)

async def send_sms_service(phone_number):
    """发送短信验证码"""
    credentials = AccessKeyCredential(os.environ['ALIBABA_CLOUD_ACCESS_KEY_ID'], os.environ['ALIBABA_CLOUD_ACCESS_KEY_SECRET'])

    client = AcsClient(region_id='cn-hangzhou', credential=credentials)

    request = SendSmsRequest()
    request.set_accept_format('json')

    request.set_PhoneNumbers(phone_number)
    request.set_SignName("深圳市花美家人工智能")
    request.set_TemplateCode("SMS_173645861")

    code = str(random.randint(0, 999999)).zfill(6)
    request.set_TemplateParam("{\"code\":\"" + code + "\"}")

    client.do_action_with_exception(request)

    redis_client.setex(f"sms_code:{phone_number}", 20 * 60, code)

async def validate_sms_service(phone_number, verify_code):
    """验证短信验证码"""
    stored_code = redis_client.get(f"sms_code:{phone_number}")
    is_valid = stored_code is not None and verify_code == stored_code
    return is_valid

def maintain_user(phone_number, db_pool):
    """维护用户信息表"""
    try:
        with db_pool.get_connection() as conn:
            with conn.cursor(dictionary=True, buffered=True) as cursor:
                cursor.execute("""
                    INSERT INTO user
                        (phone_number, userName, lastLoginTime)
                    VALUES
                        (%s, %s, Now())
                    ON DUPLICATE KEY UPDATE
                        lastLoginTime = Now()
                    """,
                    (phone_number, f'用户{phone_number}')
                )
                conn.commit()
    except mysql.connector.Error as e:
        logger.error(f"数据表 user 维护失败, phone_number: {phone_number}, error: {e}")
        if conn:
            conn.rollback()
        raise
