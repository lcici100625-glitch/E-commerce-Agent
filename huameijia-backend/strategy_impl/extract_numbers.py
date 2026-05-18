from utils.maintain_chat_history import save_many_to_chat_history
import re

def extract_numbers(phone_number, chat_id, db_pool, user_input):
    invalid_selection_reply = "请输入序号 1~4 来确定您要选择的花束"
    
    digit_map = {
        '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, 
        '6': 6, '7': 7, '8': 8, '9': 9,
        '一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
        '六': 6, '七': 7, '八': 8, '九': 9,
        'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
        'six': 6, 'seven': 7, 'eight': 8, 'nine': 9,
        'first': 1, 'second': 2, 'third': 3, 'fourth': 4
    }
    
    # 排除多位数汉字数字
    pattern = re.compile(
        r'(?<!\d)([1-9])(?!\d)|'                # 独立阿拉伯数字
        r'(?<![十百千万零一二三四五六七八九])([一二三四五六七八九])(?![十百千万零一二三四五六七八九])|'  # 独立汉字数字
        r'\b(one|two|three|four|five|six|seven|eight|nine|first|second|third|fourth)\b',  # 独立英文单词
        flags=re.IGNORECASE
    )
    
    match = pattern.search(user_input)
    if not match:
        save_selection_and_reply(phone_number, chat_id, db_pool, user_input, invalid_selection_reply)
        return invalid_selection_reply
    
    # 提取匹配的字符串（过滤空组）
    matched_str = next((s for s in match.groups() if s is not None), None)
    
    # 转换为小写后通过映射表转为整数
    digit = digit_map.get(matched_str.lower() if matched_str else None)
    
    if digit and digit <= 4:
        valid_selection_reply = f"好的，已保存您选择的第{digit + 1}束花"
        save_selection_and_reply(phone_number, chat_id, db_pool, user_input, valid_selection_reply)
        return digit
    return invalid_selection_reply

def save_selection_and_reply(phone_number, chat_id, db_pool, user_input, assistant_output):
    """保存用户表达选择的输入 和系统回复"""
    message_list = [
        ("user", user_input, phone_number, chat_id),
        ("assistant", assistant_output, phone_number, chat_id)
    ]
    save_many_to_chat_history(phone_number, chat_id, db_pool, message_list)
    