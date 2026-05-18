from mcp.tools import ALL_TOOLS, TOOL_MAPPING, SendFlowerData
from strategy_impl.send_flower_info import SendFlowerInfo
from strategy_impl.flower_processor import KeepAsk
from strategy_impl.match_series_to_flower import match_series_to_flower
from utils.order_management import del_order
from utils.register import send_sms_service, validate_sms_service, maintain_user
from utils.maintain_chat_history import get_chat_history
from utils.llm import non_stream_llm
from utils.get_purse_history_service import get_purse_history_service
from utils.get_address_history_service import get_address_history_service

from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Request, status, Header, HTTPException, BackgroundTasks, Depends
from mysql.connector import pooling
import uvicorn
import logging
import redis
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

redis_client = redis.Redis(
    host=os.getenv('REDIS_HOST', 'localhost'),
    port=int(os.getenv('REDIS_PORT', 6379)),
    password=os.getenv('REDIS_PASSWORD', None),
    db=int(os.getenv('REDIS_DB', 1)),
    decode_responses=True
)

db_pool = pooling.MySQLConnectionPool(
    pool_name='app_pool',
    pool_size=30,
    host=os.getenv('MYSQL_HOST', 'localhost'),
    port=os.getenv('MYSQL_PORT', 3306),
    user=os.getenv('MYSQL_USER', 'twl'),
    password=os.getenv('MYSQL_PASSWORD', '123456'),
    database=os.getenv('HUAMEIJIA_COM_CN', 'twl'),
)

@app.post('/agent')
async def agent_router(
    request: Request,
    authorization: str = Header(...)
):
    """根据用户输入，自主选择并执行相应工具"""
    try:
        if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )
            
        data = await request.json()
        user_input = data.get("user_input")
        phone_number = data.get('phone_number')
        chat_id = data.get('chat_id')

        if not all([user_input, phone_number, chat_id]):
            return JSONResponse(
                content={"error": f"user_input: {user_input}, phone_number: {phone_number}, chat_id: {chat_id}"},
                status_code=status.HTTP_400_BAD_REQUEST
            )

        result = get_chat_history(phone_number, chat_id, db_pool)
        chat_history = [{"role": row["role"], "content": row["content"]} for row in result]
        
        prompt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'prompts', 'agent.txt')
        with open(prompt_path, 'r', encoding='utf-8') as f:
            system_prompt_template = f.read()
        system_prompt = system_prompt_template.format(
            json.dumps(ALL_TOOLS, indent=2, ensure_ascii=False), 
            json.dumps(chat_history[-4:], indent=2, ensure_ascii=False)
        )
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]
        tool_call_str = non_stream_llm(messages)
        tool_call = json.loads(tool_call_str)
        
        name = tool_call.get("name")
        
        if name in TOOL_MAPPING:
            tool_function = TOOL_MAPPING[name]
            request_data = SendFlowerData(
                user_input=user_input,
                phone_number=phone_number,
                chat_id=chat_id,
                db_pool=db_pool
            )
            result = await tool_function(request_data)
            if isinstance(result, StreamingResponse):
                return result
            return JSONResponse(content=result)
        logger.error(f"Can not find tool function for {name}")
        raise

    except Exception as e:
        return JSONResponse(
            content={"error": f"Agent执行出错: {e}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@app.post('/select-flower')
async def select_flower(
    request: Request,
    authorization: str = Header(...)
):
    """用户通过点击（而非对话）来选择鲜花"""
    try:
        if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )
            
        data = await request.json()
        index = data.get("index")
        phone_number = data.get('phone_number')
        chat_id = data.get('chat_id')

        if not all([str(index), phone_number, chat_id]):
            return JSONResponse(
                content={"error": f"index: {index}, phone_number: {phone_number}, chat_id: {chat_id}"},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        user_input = f"我要选择索引为{index}（从0开始计数）的鲜花"
        send_flower_info_instance = SendFlowerInfo(user_input, phone_number, chat_id, db_pool)
        send_flower_info_instance.get_selected_flower(index)
        
        # 用户选完花后，立刻跳转到“确认订单”环节
        keep_ask = KeepAsk(
            "你好",
            phone_number,
            chat_id,
            db_pool,
            input_to_slot_prompt_file='input_to_slot_delivery.txt',
            slots=["time", "address", "recipient", "recipient_phone_number", "need_card"],
            table_name='order'
        )
        ask_content = await keep_ask.ask_for_missing_slots()
        return {
            "intent": "select_flower",
            "answer": ask_content
        }
        
    except Exception as e:
        return JSONResponse(
            content={"error": f"/select-flower 接口出错: {e}"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

# @app.post('/hind-brain')
# async def hind_brain(
#     request: Request,
#     authorization: str = Header(...)
# ):
#     """支付"""
#     try:
#         if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
#             raise HTTPException(
#                 status_code=status.HTTP_401_UNAUTHORIZED,
#                 detail="Invalid authorization header"
#             )
            
#         data = await request.json()
#         phone_number = data.get('phone_number')
#         chat_id = data.get('chat_id')
        
#         if not all([phone_number, chat_id]):
#             return JSONResponse(
#                 content={"error": "phone_number, chat_id are required"},
#                 status_code=status.HTTP_400_BAD_REQUEST
#             )
    
#         return submit_order(phone_number, chat_id, db_pool)
    
#     except Exception as e:
#         raise Exception(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail=f"Server error: {e}"
#         )

@app.post('/cancel-order')
async def cancel_order(
    request: Request,
    authorization: str = Header(...)
):
    """重填配送信息"""
    try:
        if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )
            
        data = await request.json()
        phone_number = data.get("phone_number")
        chat_id = data.get('chat_id')
        
        if not all([phone_number, chat_id]):
            return JSONResponse(
                content={"error": "phone_number, chat_id are required"},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        del_status = del_order(phone_number, chat_id, db_pool)
        if del_status:
            return JSONResponse(
                content={"answer": "已取消订单"},
                status_code=status.HTTP_200_OK
            )
        return JSONResponse(
            content={"error": "取消订单失败"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    except Exception as e:
        raise Exception(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"服务器内部错误: {e}"
        )

@app.post('/send-sms')
async def send_sms(
    request: Request,
    authorization: str = Header(...)
):
    """发送短信验证码"""
    try:
        if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )
            
        data = await request.json()
        phone_number = data.get('phone_number')
        if not phone_number:
            return JSONResponse(
                content={"error": "No phone_number provided in body"},
                status_code=status.HTTP_400_BAD_REQUEST
            )

        await send_sms_service(phone_number)
        
        return JSONResponse(
            content={"answer": "已发送短信验证码"},
            status_code=status.HTTP_200_OK
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"发送短信失败: {e}"
        )

@app.post('/validate-sms')
async def validate_sms(
    request: Request,
    background_tasks: BackgroundTasks,
    authorization: str = Header(...)
):
    """验证短信验证码"""
    try:
        if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )
            
        data = await request.json()
        phone_number = data['phone_number']
        verify_code = data['verify_code']
        if not phone_number or not verify_code:
            return JSONResponse(
                content={"error": f"phone_number: {phone_number}, verify_code: {verify_code}"},
                status_code=status.HTTP_400_BAD_REQUEST
            )
            
        is_valid = await validate_sms_service(phone_number, verify_code)
        
        if is_valid:
            background_tasks.add_task(maintain_user, phone_number, db_pool)
        
        return JSONResponse(
            content={"is_valid": is_valid},
            status_code=status.HTTP_200_OK
        )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"服务器内部错误: {e}"
        )

@app.post('/get-flower-from-series')
async def get_flower_from_series(
    request: Request,
    authorization: str = Header(...)
):
    """根据系列名称 获取对应的 鲜花信息"""
    try:
        if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )

        data = await request.json()
        series = data.get('series')
        
        return match_series_to_flower(db_pool, series)
    
    except Exception as e:
        raise Exception(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"服务器内部错误: {e}"
        )

@app.post('/get-purse-history')
async def get_purse_history(
    request: Request,
    authorization: str = Header(...)
):
    """获取用户的购买历史"""
    try:
        if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )
            
        data = await request.json()
        phone_number = data.get("phone_number")
        
        order_info_list = get_purse_history_service(phone_number, db_pool)
        
        return JSONResponse(
            content={"order_info_list": order_info_list},
            status_code=status.HTTP_200_OK
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"服务器内部错误: {e}"
        )

@app.post('/get-address-history')
async def get_address_history(
    request: Request,
    authorization: str = Header(...)
):
    """获取用户的购买历史"""
    try:
        if authorization != "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authorization header"
            )
            
        data = await request.json()
        phone_number = data.get("phone_number")
        
        address_info_list = get_address_history_service(phone_number, db_pool)
        
        return JSONResponse(
            content={"address_info_list": address_info_list},
            status_code=status.HTTP_200_OK
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"服务器内部错误: {e}"
        )


if __name__ == "__main__":
    uvicorn.run(host="0.0.0.0", port=8000)
