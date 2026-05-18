import mysql.connector
import logging
import json
import os
import re

from utils.llm import non_stream_llm
from utils.maintain_chat_history import save_many_to_chat_history
from strategy_impl.other_processor import OtherProcessor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SendFlowerInfo:
    def __init__(self, user_input, phone_number, chat_id, db_pool):
        self.extract_prompt = ''
        self.extracted_slots = {}
        self.context_of_extract_slot = []
        
        self.phone_number = phone_number
        self.chat_id = chat_id
        self.user_input = user_input
        self.db_pool = db_pool
        
        self._load_extract_prompt()
    
    def _load_extract_prompt(self):
        """加载 input_to_slot 提示词"""
        try:
            prompt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'prompts', 'input_to_slot_flower.txt')
            with open(prompt_path, 'r', encoding='utf-8') as f:
                self.extract_prompt = f.read()
        except Exception as e:
            logger.error(f"加载 input_to_slot 提示词失败：{e}")
            self.extract_prompt = ''
    
    def main(self):
        # 从用户输入中提取词槽
        result = self.extract_slots_from_input()
        
        # 若未提取到词槽，则说明用户意图是其他
        if result:
            return result
        
        self._load_existing_slots()
        
        recipient=self.extracted_slots.get('recipient')
        flower_name=self.extracted_slots.get('flower_name')
        price_range=self.extracted_slots.get('price_range')
        occasion=self.extracted_slots.get('occasion')
        
        # 从数据库查询和词槽匹配的花
        flower_info_list = self.select_flower_from_db(recipient, flower_name, price_range, occasion)

        self.save_flower_info(flower_info_list)
        self.save_user_input_and_flower_name(flower_info_list)

        answer = f"亲，以下是按照您的要求，为您推荐的鲜花，您可以点击选择想要的花，或提出更多需求哦"
        
        return {
            "answer": answer,
            "flower_info_list": flower_info_list
        }

    def extract_slots_from_input(self):
        """从用户输入中提取 词槽 和 上下文"""                
        self.context_of_extract_slot.append({"role": "system", "content": self.extract_prompt})
        self.context_of_extract_slot.append({"role": "user", "content": self.user_input})
        
        # 从用户输入中提取词槽
        slots_str = non_stream_llm(self.context_of_extract_slot)
        
        if slots_str.count("null") >= 4:
            other_processor = OtherProcessor(self.phone_number, self.chat_id, self.user_input, self.db_pool)
            return other_processor.answer()
        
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
                        INSERT INTO `slot`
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

    def _load_existing_slots(self):
        """加载词槽"""
        try:
            with self.db_pool.get_connection() as conn:
                with conn.cursor(dictionary=True, buffered=True) as cursor:
                    cursor.execute("""
                        SELECT recipient, flower_name, price_range, occasion
                        FROM `slot`
                        WHERE phone_number = %s AND chat_id = %s
                        """, 
                        (self.phone_number, self.chat_id)
                    )
                    result = cursor.fetchone()
            self.extracted_slots = result if result else {}
        except mysql.connector.Error as e:
            logger.error(f"数据库查询失败: - phone_number: {self.phone_number}, chat_id: {self.chat_id}, error: {e}")
            raise

    def save_user_input_and_flower_name(self, flower_info_list):
        """存储花名到数据库"""
        user_input_and_flower_name = [
            ('user', self.user_input, self.phone_number, self.chat_id),
            ('assistant', json.dumps([item['flower_name'] for item in flower_info_list], ensure_ascii=False), self.phone_number, self.chat_id)
        ]
        save_many_to_chat_history(self.phone_number, self.chat_id, self.db_pool, user_input_and_flower_name)

    def save_flower_info(self, flower_info_list):
        """存储花的信息到数据库"""
        try:
            with self.db_pool.get_connection() as conn:
                with conn.cursor(dictionary=True, buffered=True) as cursor:
                    cursor.execute("""
                        INSERT INTO `order`
                            (`flower_info_list`, `phone_number`, `chat_id`)
                        VALUES
                            (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                            `flower_info_list` = VALUES(`flower_info_list`)
                        """,
                        (json.dumps(flower_info_list, ensure_ascii=False), self.phone_number, self.chat_id)
                    )
                    conn.commit()
        except Exception as e:
            logger.error(f"存储花的信息失败: - phone_number: {self.phone_number}, chat_id: {self.chat_id}, error: {e}")
            raise

    def get_selected_flower(self, index):
        """用户选择的花的信息"""
        try:
            with self.db_pool.get_connection() as conn:
                with conn.cursor(dictionary=True, buffered=True) as cursor:
                    cursor.execute("""
                        INSERT INTO `chat_history`
                            (role, content, phone_number, chat_id)
                        VALUES
                            (%s, %s, %s, %s)
                        """,
                        ("user", self.user_input, self.phone_number, self.chat_id)
                    )
                    conn.commit()
                    
                    cursor.execute("""
                        SELECT flower_info_list
                        FROM `order`
                        WHERE phone_number = %s AND chat_id = %s
                        """,
                        (self.phone_number, self.chat_id)
                    )
                    result = cursor.fetchone()
            
                    if not result or not result['flower_info_list']:
                        logger.error(f"未找到flower_info_list: phone_number={self.phone_number}, chat_id={self.chat_id}, error: {e}")
                        raise
                    
                    flower_info_list = json.loads(result['flower_info_list'])
                    selected_flower_dict = flower_info_list[index]
                    
                    PID = selected_flower_dict['PID']
                    flower_name = selected_flower_dict['flower_name']
                    price = selected_flower_dict['price']
                    image_url = selected_flower_dict['image']

                    cursor.execute("""
                        UPDATE `order`
                        SET PID = %s,
                            flower_name = %s,
                            price = %s,
                            image_url = %s
                        WHERE phone_number = %s AND chat_id = %s
                        """,
                        (PID, flower_name, price, image_url, self.phone_number, self.chat_id)
                    )
                    conn.commit()
        except mysql.connector.Error as e:
            logger.error(f"加载花的信息失败：- phone_number: {self.phone_number}, chat_id: {self.chat_id}, index: {index}, error: {e}")
            if conn:
                conn.rollback()
            raise
        
    def select_flower_from_db(
        self,
        recipient=None,
        flower_name=None,
        price_range=None,
        occasion=None,
        ):
        price_range_input = price_range if price_range else "[0, 999999]"
            
        price_range_list = list(map(int, price_range_input.strip("[]").split(",")))
        min_price = float(price_range_list[0])
        max_price = float(price_range_list[1])
        
        if min_price == max_price:
            min_price *= 0.5
            max_price *= 1.5

        conn = None
        cursor = None
        try:
            conn = mysql.connector.connect(
                host=os.getenv('MYSQL_HOST', 'localhost'),
                port=int(os.getenv('MYSQL_PORT', 3306)),
                user=os.getenv('MYSQL_USER', 'root'),
                password=os.getenv('MYSQL_PASSWORD', '123456'),
                database=os.getenv('FLOWER_INFO_DATABASE', 'huameijia_com_cn')
            )
            cursor = conn.cursor(dictionary=True)
            
            # 1. 初始数据获取
            cursor.execute(
                """
                SELECT ID, PID, flower_name, price, image, commodity_name, recipient, occasion
                FROM flower_info
                """
            )
            working_list = cursor.fetchall()

            if not working_list:
                return []

            # 2. 在Python中分阶段过滤和设置匹配标志

            # 阶段: flower_name
            exact_match_results = []
            for item in working_list:
                if flower_name:
                    item_fn = item.get('flower_name', '') or ""
                    query_color_flowers = flower_name.split('+')
                    db_color_flowers = item_fn.split('+')
                    
                    # 提取花名，忽略颜色描述
                    def extract_flower_names(flower_list): 
                        flower_names = []
                        for flower in flower_list:
                            flower = re.sub(r'[一-龥]+色', '', flower)
                            if flower.strip():
                                flower_names.append(flower.strip())
                        
                        return flower_names
                    
                    query_flowers = extract_flower_names(query_color_flowers)
                    db_flowers = extract_flower_names(db_color_flowers)
                    
                    fuzzy_matched = True
                    for query_flower in query_flowers:
                        if not any(query_flower in db_flower for db_flower in db_flowers):
                            fuzzy_matched = False
                            break
                    
                    exact_matched = True
                    for query_color_flower in query_color_flowers:
                        if not any(query_color_flower in db_color_flower for db_color_flower in db_color_flowers):
                            exact_matched = False
                            break
                    
                    if exact_matched:
                        exact_match_results.append(item)
                    
                    item['flower_match_flag'] = 1 if fuzzy_matched else 0
                else:
                    item['flower_match_flag'] = 1
            
            if flower_name:
                potential_next_list = [item for item in working_list if item['flower_match_flag'] == 1]
                if potential_next_list:
                    working_list = potential_next_list
                # else: working_list 保持不变 (回退)

            # 阶段: price
            for item in working_list:
                item_price = item.get('price')
                if item_price is not None:
                    try:
                        item_price_float = float(item_price)
                        item['price_match_flag'] = 1 if min_price <= item_price_float <= max_price else 0
                    except ValueError:
                        item['price_match_flag'] = 0 #价格无法转换为浮点数，不匹配
                else:
                    item['price_match_flag'] = 0 #价格为NULL，不匹配价格范围
            
            potential_next_list = [item for item in working_list if item['price_match_flag'] == 1]
            if potential_next_list:
                working_list = potential_next_list
            # else: working_list 保持不变 (回退) - 如果所有商品都不在价格区间，则保留上一阶段结果

            # 阶段: recipient
            for item in working_list:
                if recipient:
                    item_sr = item.get('recipient', '') or "" # 确保是字符串
                    item['recipients_match_flag'] = 1 if recipient.lower() in item_sr.lower() else 0
                else:
                    item['recipients_match_flag'] = 1
            
            if recipient:
                potential_next_list = [item for item in working_list if item['recipients_match_flag'] == 1]
                if potential_next_list:
                    working_list = potential_next_list
                # else: working_list 保持不变 (回退)

            # 阶段: occasion
            for item in working_list:
                if occasion:
                    item_so = item.get('occasion', '') or "" # 确保是字符串
                    item['occasion_match_flag'] = 1 if occasion.lower() in item_so.lower() else 0
                else:
                    item['occasion_match_flag'] = 1
            
            if occasion:
                potential_next_list = [item for item in working_list if item['occasion_match_flag'] == 1]
                if potential_next_list:
                    working_list = potential_next_list
                # else: working_list 保持不变 (回退)

            # 3. 计算总匹配得分
            for item in working_list:
                item['match_score'] = (
                    item.get('flower_match_flag', 0) +
                    item.get('price_match_flag', 0) +
                    item.get('recipients_match_flag', 0) +
                    item.get('occasion_match_flag', 0)
                )

            # 4. 排序
            # SQL original: ORDER BY flower_match DESC, price_match DESC, 
            #                      recipients_match DESC, occasion_match DESC, match_score DESC, ID DESC
            working_list.sort(key=lambda x: (
                x.get('flower_match_flag', 0),
                x.get('price_match_flag', 0),
                x.get('recipients_match_flag', 0),
                x.get('occasion_match_flag', 0),
                x.get('match_score', 0),
                x.get('ID', 0)
            ), reverse=True)
            
            # 5. 移除匹配标志字段
            for item in working_list:
                item.pop('flower_match_flag', None)
                item.pop('price_match_flag', None)
                item.pop('recipients_match_flag', None)
                item.pop('occasion_match_flag', None)
                item.pop('match_score', None)

            # 6. 添加“带颜色”的花
            if exact_match_results and '色' in flower_name:
                # 检查重复
                existing_pids = {item['PID'] for item in working_list}
                
                for item in exact_match_results:
                    if item['PID'] not in existing_pids:
                        working_list.insert(0, item)
                        existing_pids.add(item['PID'])
            
            # 7. 结果限制
            working_list = working_list[:4]
            
            # 8. 格式化输出
            if working_list:
                for item in working_list:
                    if 'price' in item:
                        item['price'] = f"{float(item['price']):.2f}" if item.get('price') else '0.00'
                return working_list
            return []
        
        except Exception as e:
            logger.error(f"数据库操作或数据处理失败：{e}")
            return []
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    # def select_flower_from_db(
    #     self,
    #     flower_name=None,
    #     num=None,
    #     price_range=None,
    #     color=None,
    #     recipient=None,
    #     occasion=None
    #     ):
    #     """查询数据库"""            
    #     price_range_list = list(map(int, price_range.strip("[]").split(",")))
    #     min_price = price_range_list[0]
    #     max_price = price_range_list[1]
    #     if min_price == max_price:
    #         min_price *= 0.5
    #         max_price *= 1.5

    #     try:
    #         conn = mysql.connector.connect(
    #             host=os.getenv('MYSQL_HOST', 'localhost'),
    #             port=os.getenv('MYSQL_PORT', 3306),
    #             user=os.getenv('MYSQL_USER', 'root'),
    #             password=os.getenv('MYSQL_PASSWORD', '123456'),
    #             database=os.getenv('FLOWER_INFO_DATABASE', 'huameijia_com_cn')
    #         )
    #         cursor = conn.cursor(dictionary=True)
            
    #         flower_name_pattern = f"%{flower_name}%" if flower_name else None
    #         color_pattern = f"%{color}%" if color else None
    #         recipient_pattern = f"%{recipient}%" if recipient else None
    #         occasion_pattern = f"%{occasion}%" if occasion else None

    #         # Mysql 8.0 支持 CTE
    #         # params = (
    #         #     # FlowerFilter
    #         #     flower_name_pattern,
    #         #     flower_name,
    #         #     flower_name_pattern,
                
    #         #     # FlowerFallback
    #         #     flower_name,
    #         #     flower_name_pattern,
                
    #         #     # ColorFilter
    #         #     color_pattern,
    #         #     color,
    #         #     color_pattern,

    #         #     # ColorFallback
    #         #     color,
    #         #     color_pattern,

    #         #     # PriceFilter
    #         #     min_price,
    #         #     max_price,
    #         #     min_price,
    #         #     max_price,
    #         #     min_price,
    #         #     max_price,
    #         #     min_price,
    #         #     max_price,

    #         #     # PriceFallback
    #         #     min_price,
    #         #     max_price,
    #         #     min_price,
    #         #     max_price,

    #         #     # RecipientsFilter
    #         #     recipient_pattern,
    #         #     recipient,
    #         #     recipient_pattern,

    #         #     # RecipientsFallback
    #         #     recipient,
    #         #     recipient_pattern,

    #         #     # OccasionFilter
    #         #     occasion_pattern,
    #         #     occasion,
    #         #     occasion_pattern,

    #         #     # OccasionFallback
    #         #     occasion,
    #         #     occasion_pattern,
    #         # )

    #         # sql = """
    #         #     WITH FlowerFilter AS (
    #         #         SELECT 
    #         #             *,
    #         #             (flower_name LIKE COALESCE(%s, '%%')) AS flower_match
    #         #         FROM flower_info
    #         #         WHERE CASE
    #         #             WHEN %s IS NOT NULL THEN flower_name LIKE %s
    #         #             ELSE TRUE
    #         #             END
    #         #     ),
    #         #     FlowerFallback AS (
    #         #         SELECT * FROM FlowerFilter
    #         #         UNION ALL
    #         #         SELECT
    #         #             a.*,
    #         #             CASE
    #         #                 WHEN %s IS NOT NULL THEN flower_name LIKE %s
    #         #                 ELSE TRUE
    #         #                 END AS flower_match
    #         #             FROM flower_info a
    #         #         WHERE NOT EXISTS (SELECT 1 FROM FlowerFilter)
    #         #     ),
    #         #     ColorFilter AS (
    #         #         SELECT 
    #         #             *,
    #         #             (color LIKE COALESCE(%s, '%%')) AS color_match
    #         #         FROM FlowerFallback
    #         #         WHERE CASE 
    #         #             WHEN %s IS NOT NULL THEN color LIKE %s 
    #         #             ELSE TRUE 
    #         #             END
    #         #     ),
    #         #     ColorFallback AS (
    #         #         SELECT * FROM ColorFilter
    #         #         UNION ALL
    #         #         SELECT 
    #         #             f.*,
    #         #             CASE 
    #         #                 WHEN %s IS NOT NULL THEN (color LIKE %s)
    #         #                 ELSE TRUE 
    #         #             END AS color_match
    #         #         FROM FlowerFallback f
    #         #         WHERE NOT EXISTS (SELECT 1 FROM ColorFilter)
    #         #     ),
    #         #     PriceFilter AS (
    #         #         SELECT 
    #         #             *,
    #         #             CASE
    #         #                 WHEN %s IS NOT NULL OR %s IS NOT NULL
    #         #                 THEN (price BETWEEN %s AND %s)
    #         #                 ELSE TRUE
    #         #             END AS price_match
    #         #         FROM ColorFallback
    #         #         WHERE CASE 
    #         #             WHEN %s IS NOT NULL OR %s IS NOT NULL 
    #         #             THEN price BETWEEN %s AND %s 
    #         #             ELSE TRUE 
    #         #             END
    #         #     ),
    #         #     PriceFallback AS (
    #         #         SELECT * FROM PriceFilter
    #         #         UNION ALL
    #         #         SELECT 
    #         #             c.*,
    #         #             CASE 
    #         #                 WHEN %s IS NOT NULL OR %s IS NOT NULL 
    #         #                 THEN (price BETWEEN %s AND %s)
    #         #                 ELSE TRUE 
    #         #             END AS price_match
    #         #         FROM ColorFallback c
    #         #         WHERE NOT EXISTS (SELECT 1 FROM PriceFilter)
    #         #     ),
    #         #     RecipientsFilter AS (
    #         #         SELECT 
    #         #             *,
    #         #             (recipient LIKE COALESCE(%s, '%%')) AS recipients_match
    #         #         FROM PriceFallback
    #         #         WHERE CASE
    #         #             WHEN %s IS NOT NULL THEN recipient LIKE %s
    #         #             ELSE TRUE 
    #         #             END
    #         #     ),
    #         #     RecipientsFallback AS (
    #         #         SELECT * FROM RecipientsFilter
    #         #         UNION ALL
    #         #         SELECT 
    #         #             p.*,
    #         #             CASE 
    #         #                 WHEN %s IS NOT NULL THEN (recipient LIKE %s)
    #         #                 ELSE TRUE 
    #         #             END AS recipients_match
    #         #         FROM PriceFallback p
    #         #         WHERE NOT EXISTS (SELECT 1 FROM RecipientsFilter)
    #         #     ),
    #         #     OccasionFilter AS (
    #         #         SELECT 
    #         #             *,
    #         #             (occasion LIKE COALESCE(%s, '%%')) AS occasion_match
    #         #         FROM RecipientsFallback
    #         #         WHERE CASE
    #         #             WHEN %s IS NOT NULL THEN occasion LIKE %s
    #         #             ELSE TRUE 
    #         #             END
    #         #     ),
    #         #     OccasionFallback AS (
    #         #         SELECT * FROM OccasionFilter
    #         #         UNION ALL
    #         #         SELECT 
    #         #             r.*,
    #         #             CASE 
    #         #                 WHEN %s IS NOT NULL THEN (occasion LIKE %s)
    #         #                 ELSE TRUE 
    #         #             END AS occasion_match
    #         #         FROM RecipientsFallback r
    #         #         WHERE NOT EXISTS (SELECT 1 FROM OccasionFilter)
    #         #     )
    #         #     SELECT 
    #         #         commodity_name, PID, flower_name, price, image,
    #         #         (flower_match + color_match + price_match + recipients_match + occasion_match) AS match_score
    #         #     FROM OccasionFallback
    #         #     ORDER BY 
    #         #         flower_match DESC,
    #         #         color_match DESC,
    #         #         price_match DESC,
    #         #         recipients_match DESC,
    #         #         occasion_match DESC,
    #         #         match_score DESC,
    #         #         ID DESC
    #         #     LIMIT 6;
    #         # """
    #         cursor.execute(sql, params)
    #         phase2_results = cursor.fetchall()
    #         results = [item for item in phase2_results]

    #         if len(results) > 0:
    #             return [
    #                 '\n'.join([
    #                     str(item['PID']),
    #                     item['flower_name'],
    #                     f"{float(item['price']):.2f}",
    #                     item['image'],
    #                     item['commodity_name'],
    #                 ]) for item in results
    #             ]
    #         return []
        
    #     except Exception as e:
    #         logger.error(f"数据库操作失败：{e}")
    #         return []
    #     finally:
    #         if cursor:
    #             cursor.close()
    #         if conn:
    #             conn.close()