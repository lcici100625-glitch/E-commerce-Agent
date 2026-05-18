from utils.llm import non_stream_llm
from utils.maintain_chat_history import save_one_to_chat_history
import mysql.connector
import logging
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KeepAsk:
    def __init__(
            self, 
            user_input: str, 
            phone_number: str,
            chat_id: str,
            db_pool,
            input_to_slot_prompt_file = 'input_to_slot_flower.txt',
            slots = ["time", "address", "recipient", "recipient_phone_number", "need_card"],
            table_name = 'slot'
        ):
        self.user_input = user_input
        self.phone_number = phone_number
        self.chat_id = chat_id
        self.db_pool = db_pool
        self.extract_prompt = ''
        self.extracted_slots = {}
        self.missing_slots = []
        self.context_of_extract_order = []

        self.input_to_slot_prompt_file = input_to_slot_prompt_file
        self.slots = slots
        self.table_name = table_name
        
        self._load_extract_prompt()
        self._load_existing_slots()

    async def main(self):
        save_one_to_chat_history(self.phone_number, self.chat_id, self.db_pool, 'user', self.user_input)
        self.extract_slots_from_input()

        if not self.is_slot_filled():
            ask_content = await self.ask_for_missing_slots()
            return ask_content

    def _load_extract_prompt(self):
        """加载 input_to_slot 提示词"""
        try:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            prompt_path = os.path.join(current_dir, '..', 'prompts', self.input_to_slot_prompt_file)
            
            with open(prompt_path, 'r', encoding='utf-8') as f:
                self.extract_prompt = f.read()
                
        except Exception as e:
            logger.error(f"加载提示词失败：{e}")
            self.extract_prompt = ''

    def _load_existing_slots(self):
        """加载词槽"""
        try:
            with self.db_pool.get_connection() as conn:
                with conn.cursor(dictionary=True, buffered=True) as cursor:
                    columns = ', '.join(self.slots)
                    cursor.execute(f"""
                        SELECT {columns}
                        FROM `{self.table_name}`
                        WHERE phone_number = %s AND chat_id = %s
                        """, 
                        (self.phone_number, self.chat_id)
                    )
                    result = cursor.fetchone()
                        
            self.extracted_slots = result if result else {}
            
        except mysql.connector.Error as e:
            logger.error(f"数据库查询失败: {e}")
            self.extracted_slots = {}

    def extract_slots_from_input(self):
        """从用户输入中提取 词槽 和 上下文"""                
        system_prompt = f"{self.extract_prompt}\n\n# 已提取的信息\n{self.extracted_slots}"
        if self.context_of_extract_order:
            self.context_of_extract_order[0] = {"role": "system", "content": system_prompt}
        else:
            self.context_of_extract_order.insert(0, {"role": "system", "content": system_prompt})
            
        self.context_of_extract_order.append({"role": "user", "content": self.user_input})
        
        # 从用户输入中提取词槽
        slots_str = non_stream_llm(self.context_of_extract_order)

        # 更新词槽
        self.update_slot(slots_str)
        
    def update_slot(self, slots_str):
        """更新词槽"""
        slots_str = json.loads(slots_str)
        for key, value in slots_str.items():
            if value is not None and value != "":
                self.extracted_slots[key] = value
        self.save_slots()

    def save_slots(self):
        """保存词槽到数据库"""
        try:
            with self.db_pool.get_connection() as conn:
                with conn.cursor(dictionary=True, buffered=True) as cursor:
                    insert_data = {
                        'phone_number': self.phone_number,
                        'chat_id': self.chat_id
                    }
                    insert_data.update(self.extracted_slots)

                    columns = ', '.join(insert_data.keys())
                    placeholders = ', '.join(['%s'] * len(insert_data))
                    update_list = [f"{k}=VALUES({k})" 
                                        for k in insert_data
                                        if k not in ('phone_number', 'chat_id')]
                    
                    if not update_list:  # 若无需要更新的字段
                        return
                    
                    update_fields = ', '.join(update_list)
                    
                    cursor.execute(f"""
                        INSERT INTO `{self.table_name}`
                            ({columns})
                        VALUES
                            ({placeholders})
                        ON DUPLICATE KEY UPDATE
                            {update_fields}
                        """, 
                        tuple(insert_data.values())
                    )
                    conn.commit()
                    
        except Exception as e:
            logger.error(f"数据表 slot 插入失败: - phone_number: {self.phone_number}, chat_id: {self.chat_id}, error: {e}")
            if conn:
                conn.rollback()
            raise

    def is_slot_filled(self):
        """检查词槽是否完整"""
        self.missing_slots = []
        for slot in self.slots:
            if self.extracted_slots.get(slot) == None or self.extracted_slots.get(slot) == "":
                self.missing_slots.append(slot)

        return not bool(self.missing_slots)

    async def ask_for_missing_slots(self):
        """询问缺失的词槽"""
        if all(value is None or value == "" for value in self.extracted_slots.values()):
            ask_content = "您希望鲜花哪一天送达？收货地址填什么？收花人的称谓是什么？收花人的手机号码填什么？需要留言贺卡吗？"
            save_one_to_chat_history(self.phone_number, self.chat_id, self.db_pool, 'assistant', ask_content)
            return ask_content
        
        question_fragment = []
        ["time", "address", "recipient", "recipient_phone_number", "need_card"]
        if "time" in self.missing_slots:
            question_fragment.append("您希望鲜花哪一天送达")
        if "address" in self.missing_slots:
            question_fragment.append("收货地址填什么")
        if "recipient" in self.missing_slots:
            question_fragment.append("收花人的称谓是什么")
        if "recipient_phone_number" in self.missing_slots:
            question_fragment.append("收花人的手机号码填什么")
        if "need_card" in self.missing_slots:
            question_fragment.append("需要留言贺卡吗")
            
        if question_fragment:
            ask_content = "？".join(question_fragment) + "？"
            save_one_to_chat_history(self.phone_number, self.chat_id, self.db_pool, 'assistant', ask_content)
            return ask_content
