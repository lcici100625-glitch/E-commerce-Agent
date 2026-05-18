from strategy_impl.send_flower_info import SendFlowerInfo
from strategy_impl.flower_processor import KeepAsk
from strategy_impl.extend_flower_processor import ExtendFlowerProcessor
from strategy_impl.other_processor import OtherProcessor
from strategy_impl.extract_numbers import extract_numbers
from utils.order_management import is_flower_info_list

from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from typing import Any
import logging
import types
import inspect

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SendFlowerData(BaseModel):
    user_input: str = Field(description="用户的输入，用于提取购花需求，包括'送花对象'、'送花场合'、'花材颜色'、'花材'、'价格'；或从系统推荐的鲜花中选择其中一束鲜花（比如'我想要第三份'、'就要第一个吧'）")
    phone_number: str = Field(description="用户的电话号码")
    chat_id: str = Field(description="当前对话的ID")
    db_pool: Any
    
class SelectFlower(BaseModel):
    user_input: str = Field(description="用户的输入，用于提取用户选择的鲜花的索引")
    phone_number: str = Field(description="用户的电话号码")
    chat_id: str = Field(description="当前对话的ID")
    db_pool: Any
    
class ConfirmOrderData(BaseModel):
    user_input: str = Field(description="用户的输入，用于提取鲜花配送信息，包括'配送时间'、'配送地址'、'收件人姓名'、'收件人电话号码'、'是否需要贺卡'、'贺卡上的内容（比如生日快乐）'")
    phone_number: str = Field(description="用户的电话号码")
    chat_id: str = Field(description="当前对话的ID")
    db_pool: Any
    
class OtherProcessorData(BaseModel):
    user_input: str = Field(description="用户的输入")
    phone_number: str = Field(description="用户的电话号码")
    chat_id: str = Field(description="当前对话的ID")
    db_pool: Any
    
async def send_flower_info(request: SendFlowerData):
    try:
        send_flower_info_instance = SendFlowerInfo(request.user_input, request.phone_number, request.chat_id, request.db_pool)
        flower_info_or_gen = send_flower_info_instance.main()
        # if not flower_info_or_gen:
        #     no_corresponding_flower_reply = "亲，很抱歉，我们花店暂时没有您要的花束，您可以选择其他花束吗？"
        #     save_one_to_chat_history(request.phone_number, request.chat_id, request.db_pool, 'assistant', no_corresponding_flower_reply)
        #     return {
        #         "intent": "send_flower_info",
        #         "answer": no_corresponding_flower_reply
        #     }
        if inspect.isasyncgen(flower_info_or_gen):
            return StreamingResponse(flower_info_or_gen, media_type="text/event-stream")
        return {
            "intent": "send_flower_info",
            "answer": flower_info_or_gen.get("answer"),
            "flower_info_list": flower_info_or_gen.get("flower_info_list")
        }
        
    except Exception as e:
        logger.error(f"执行 send_flower_info 工具时出错: {e}")
        raise

async def select_flower(request: SelectFlower):
    if not is_flower_info_list(request.phone_number, request.chat_id, request.db_pool):
        return await other_processor(request)
    
    result = extract_numbers(request.phone_number, request.chat_id, request.db_pool, request.user_input)
    if isinstance(result, int):
        send_flower_info_instance = SendFlowerInfo(request.user_input, request.phone_number, request.chat_id, request.db_pool)
        send_flower_info_instance.get_selected_flower(result)
        
        # 用户选完花后，立刻跳转到“确认订单”环节
        keep_ask = KeepAsk(
            "你好",
            request.phone_number,
            request.chat_id,
            request.db_pool,
            input_to_slot_prompt_file='input_to_slot_delivery.txt',
            slots=["time", "address", "recipient", "recipient_phone_number", "need_card"],
            table_name='order'
        )
        ask_content = await keep_ask.ask_for_missing_slots()
        return {
            "intent": "select_flower",
            "answer": ask_content
        }
    
    return {
        "intent": "select_flower",
        "answer": result
    }
    
async def confirm_order(request: ConfirmOrderData):
    try:
        keep_ask = KeepAsk(
            request.user_input,
            request.phone_number,
            request.chat_id,
            request.db_pool,
            input_to_slot_prompt_file='input_to_slot_delivery.txt',
            slots=["time", "address", "recipient", "recipient_phone_number", "need_card"],
            table_name='order'
        )
        ask_content = await keep_ask.main()

        if ask_content:
            return {
                "intent": "confirm_order",
                "answer": ask_content
            }
        
        extend_flower_processor = ExtendFlowerProcessor(request.user_input, request.phone_number, request.chat_id, request.db_pool)
        extend_ask_content = extend_flower_processor.main()
        if isinstance(extend_ask_content, types.GeneratorType):
            return StreamingResponse(extend_ask_content, media_type="text/event-stream")
        
        if not extend_ask_content.get("showConfirmButton"):  # 询问留言卡片内容
            return {
                "intent": "confirm_order",
                "answer": extend_ask_content.get("answer", "")
            }
        return {                                             # 确认
            "intent": "confirm_button",
            "answer": extend_ask_content.get("answer", "")
        }

    except Exception as e:
        logger.error(f"执行 confirm_order 工具时出错: {e}")
        raise
    
async def other_processor(request: OtherProcessorData):
    other_processor_instance = OtherProcessor(
        request.user_input,
        request.phone_number,
        request.chat_id,
        request.db_pool
    )
    result = other_processor_instance.answer()
    if inspect.isasyncgen(result):
        return StreamingResponse(result, media_type="text/event-stream")
    return result
    
async def payment():
    return {
        "intent": "payment"
    }
    
ALL_TOOLS = [
    {
        "name": "send_flower_info",
        "description": "当用户输入中涉及'送花对象'、'送花场合'、'花材颜色'、'花材名称'、'鲜花价格'时，使用此工具。例如用户说'送给女朋友的'、'情人节适合送什么花'、'有康乃馨吗'等。这个工具可以根据用户的购花需求来推荐合适的花束。",
    },
    {
        "name": "select_flower",
        "description": "当系统为用户推荐了一系列花束，用户表示选择其中某款花时，使用此工具。例如：'我要第4个'、'就要第一个吧'、'我要红色的那个'、'我要买中间的那束'",
    },
    {
        "name": "confirm_order",
        "description": "当用户回复鲜花的配送信息（包括'配送时间'、'配送地址'、'收件人姓名'、'收件人电话号码'、'是否需要贺卡'、'贺卡上的内容（比如世界上最好的姐妹、永远在一起、生日快乐、端午安康、节日祝语、表达感谢）'）时，使用此工具。",
    },
    {
        "name": "payment",
        "description": "当系统通过询问，收集到配送信息，并且用户确认了配送信息无误后，使用此支付工具。例如：系统询问'我这边跟您确认一下订单哈，收货人姓名：XX、收货人手机号码：XX、配送地址：XX、配送日期：XX、不需要留言贺卡，对吗？'，用户回答'对'时，使用此支付工具"
    },
    {
        "name": "other_processor",
        "description": "当用户输入的内容脱离现有其他工具的处理场景，关于其他话题时，使用此工具。",
    }
]

TOOL_MAPPING = {
    "send_flower_info": send_flower_info,
    "select_flower": select_flower,
    "confirm_order": confirm_order,
    "payment": payment,
    "other_processor": other_processor
}
