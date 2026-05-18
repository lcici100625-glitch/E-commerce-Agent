import mysql.connector
import logging
import json

from strategy_impl.flower_processor import KeepAsk
from utils.llm import non_stream_llm
from utils.standardize_time import standardize_time
from utils.maintain_chat_history import save_one_to_chat_history

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ExtendFlowerProcessor(KeepAsk):
    def __init__(
            self, 
            user_input, 
            phone_number,
            chat_id,
            db_pool
        ):

        super().__init__(
            user_input=user_input,
            phone_number=phone_number,
            chat_id=chat_id,
            db_pool=db_pool,
            slots=["time", "address", "recipient", "recipient_phone_number", "need_card"],
            table_name='order',
            input_to_slot_prompt_file = "input_to_slot_card_content.txt"
        )

        self.need_card: bool
        self.context_of_extract_order = []
        
        self._load_base_slots()    # 加载 第一轮 订单词槽

        # 父类构造方法已经执行过，无需重复执行
        # super()._load_extract_prompt()
        # super()._load_ask_prompt()
        # super()._load_existing_slots()

    def main(self):
        self._load_existing_slots()
        self.process_time()
        
        if not super().is_slot_filled():
            return self.get_card_content()
        
        return self.confirm()

    def process_time(self):
        """标准化 配送时间 time"""
        self.extracted_slots["time"] = standardize_time(self.extracted_slots["time"])
        if self.extracted_slots["time"]:
            try:
                with self.db_pool.get_connection() as conn:
                    with conn.cursor(dictionary=True, buffered=True) as cursor:
                        cursor.execute("""
                            UPDATE `order`
                            SET time = %s
                            WHERE phone_number = %s AND chat_id = %s
                            """,
                            (self.extracted_slots['time'], self.phone_number, self.chat_id)
                        )
                        conn.commit()
            except Exception as e:
                logger.error(f"数据表 order 更新失败: phone_number: {self.phone_number}, chat_id: {self.chat_id}, error: {e}")
                if conn:
                    conn.rollback()
                raise

    def get_card_content(self):
        """获取留言卡片的内容"""
        self._load_extract_prompt()
        self.context_of_extract_order.append({"role": "system", "content": self.extract_prompt})
        self.context_of_extract_order.append({"role": "user", "content": self.user_input})
        slots_str = non_stream_llm(self.context_of_extract_order)
        card_content = json.loads(slots_str).get("card_content", "")
        
        if card_content:
            self.extracted_slots.update(json.loads(slots_str))
            super().save_slots()
            return self.confirm()
        return self.ask_for_card_content()

    def ask_for_card_content(self):
        """询问留言卡片需要填写的内容"""
        answer = "请问留言卡片上需要填写什么内容呢？"
        ask_content = {
            "answer": answer,
            "showConfirmButton": False
        }
        save_one_to_chat_history(self.phone_number, self.chat_id, self.db_pool, "assistant", answer)
        return ask_content
        
    def confirm(self):
        """最终确定"""
        summary_list = []
        summary_list.append(f"收货人姓名：{self.extracted_slots['recipient']}")
        summary_list.append(f"收货人手机号码：{self.extracted_slots['recipient_phone_number']}")
        summary_list.append(f"配送地址：{self.extracted_slots['address']}")
        summary_list.append(f"配送日期：{self.extracted_slots['time']}")
        summary_list.append("" if self.extracted_slots['need_card'] else "不需要留言贺卡")
        if self.extracted_slots.get("card_content"):
            summary_list.append(f"留言卡片的内容：{self.extracted_slots['card_content']}")
            
        summary_str = "我这边跟您确认一下订单哈，" + "、".join(filter(None, summary_list)) + "，对吗？"
        save_one_to_chat_history(self.phone_number, self.chat_id, self.db_pool, "assistant", summary_str)
        
        return {
            "answer": summary_str,
            "showConfirmButton": True
        }

    def _load_base_slots(self):
        """加载 第一轮 订单词槽"""
        try:
            with self.db_pool.get_connection() as conn:
                with conn.cursor(dictionary=True, buffered=True) as cursor:
                    cursor.execute("""
                        SELECT need_card
                        FROM `order`
                        WHERE phone_number = %s AND chat_id = %s
                        """,
                        (self.phone_number, self.chat_id)
                    )
                    result = cursor.fetchone()
                    
            self.need_card = result.get('need_card', False)
            if self.need_card:
                self.slots.append("card_content")
            
        except mysql.connector.Error as e:
            logger.error(f"加载 第一轮 订单词槽失败：{e}")
            raise
    