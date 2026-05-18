from utils.llm import stream_llm
from utils.maintain_chat_history import save_many_to_chat_history, get_chat_history
import mysql.connector
import logging
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OtherProcessor:
    def __init__(
        self,
        user_input,
        phone_number,
        chat_id,
        db_pool
    ):
        self.input_to_slot_prompt_file = "other.txt"
        self.system_prompt = ""
        self.user_input = user_input
        self.phone_number = phone_number
        self.chat_id = chat_id
        self.db_pool = db_pool
        
        self._load_prompt()
        
    def _load_prompt(self):
        """加载提示词"""
        try:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            prompt_path = os.path.join(current_dir, '..', 'prompts', self.input_to_slot_prompt_file)
            
            with open(prompt_path, 'r', encoding='utf-8') as f:
                self.system_prompt = f.read()
                
        except Exception as e:
            logger.error(f"加载提示词失败：{e}")
            self.system_prompt = ''
            
    def _load_other_conversation_history(self):
        """加载词槽提取历史"""
        result = get_chat_history(self.phone_number, self.chat_id, self.db_pool)
        
        self.other_conversation_history = [
            {"role": row["role"], "content": row["content"]}
            for row in result
        ]

    def _save_other_conversation_history(self):
        """保存词槽提取历史"""
        message_list = []
        for message in self.other_conversation_history[-2:]:
            role = message.get('role')
            content = message.get('content')
            if role and content:
                message_list.append((role, content, self.phone_number, self.chat_id))
                
        if message_list:
            save_many_to_chat_history(self.phone_number, self.chat_id, self.db_pool, message_list)
            
    async def answer(self):
        """回复用户，引导用户到现有处理器"""
        self._load_other_conversation_history()
        
        if self.other_conversation_history:
            self.other_conversation_history[0] = {"role": "system", "content": self.system_prompt}
        else:
            self.other_conversation_history.insert(0, {"role": "system", "content": self.system_prompt})
            
        self.other_conversation_history.append({"role": "user", "content": self.user_input})
        
        full_text_content = []
        async for response in stream_llm(self.other_conversation_history):
            finish_reason = response.choices[0].finish_reason
            content = response.choices[0].delta.content
            
            if finish_reason:
                full_answer = ''.join(full_text_content)
                self.other_conversation_history.append({"role": "assistant", "content": full_answer})
                self._save_other_conversation_history()
            else:
                full_text_content.append(content)
                yield content
                