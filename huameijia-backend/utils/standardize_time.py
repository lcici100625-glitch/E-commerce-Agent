import calendar
from datetime import datetime, timedelta
import json
import re
import os

from utils.llm import non_stream_llm

def standardize_time(user_input):
    if not user_input:
        return
    
    # 获取当前北京时间（含时区处理）
    now = datetime.utcnow() + timedelta(hours=8)

    current_year = now.year
    current_month = now.month
    current_day = now.day

    today_weekday = now.weekday() + 1                                    # 今天周几 2
    
    # 增强中文表达式兼容性
    replacements = {
        '点': '时',
        '号': '日',
        '礼拜': '周',
        '星期': '周'
    }
    normalized_input = user_input
    for old, new in replacements.items():
        normalized_input = normalized_input.replace(old, new)

    if any(word in normalized_input for word in ["现在", "马上", "立刻", "立即"]):
        return now.strftime('%Y-%m-%d')
    
    if '今' in normalized_input:
        return now.strftime('%Y-%m-%d')
    
    if '明' in normalized_input:
        return (now + timedelta(days=1)).strftime('%Y-%m-%d')

    # 「(大+)后天」模式
    if '后天' in normalized_input:
        # 「大」的数量
        match = re.match(r'^大+(?=后天)', user_input)
        if match:
            da_count = len(match.group())  # 「大」的数量
            total_days = 2 + da_count
            return (now + timedelta(days=total_days)).strftime('%Y-%m-%d')
        else:
            return (now + timedelta(days=2)).strftime('%Y-%m-%d')

    # 「(下+)周」模式
    if '周' in normalized_input:
        # 「下」的数量，“下”和“周”之间的‘非下’字符数量的宽容度为0~2
        match = re.match(r'^(下+)([^下]{0,2})周', normalized_input)
        xia_count = len(match.group(1)) if match and len(match.group(2)) <= 2 else 0

        # 用户输入了周“几”，默认周一
        match = re.search(r'周([一二三四五六七日天])', normalized_input)
        if match:
            day_str = match.group(1)  # 提取"周"后的汉字
        weekday_map = {'一':1, '二':2, '三':3, '四':4, '五':5, '六':6, '日':7, '天':7}
        target_weekday = weekday_map.get(day_str[-1], 0)

        gap = abs(today_weekday - target_weekday)

        # 假设用户输入 周1/2 或 下周1/2，今天 周2
        if target_weekday <= today_weekday:
            # 用户输入 周1/2
            if xia_count == 0:
                # 加一个“下”，周1/2 => 下周1/2
                total_days = (xia_count + 1) * 7 - gap

            # 用户输入 下周1/2
            else:
                total_days = xia_count * 7 - gap

        # 假设用户输入（下）周3~7，今天 周2
        else:
            total_days = xia_count * 7 + gap

        return (now + timedelta(days=total_days)).strftime('%Y-%m-%d')
    
    # 「(下+)月 + 日」模式
    if '月' in normalized_input:
        # 「下」的数量，“下”和“月”之间的‘非下’字符数量的宽容度为0~2
        match = re.match(r'^(下+)([^下]{0,2})月', normalized_input)
        xia_count = len(match.group(1)) if match and len(match.group(2)) <= 2 else 0
        # 处理下个月叠加
        if xia_count > 0:
            total_months = current_month + xia_count
            year_add, adjusted_month = divmod(total_months, 12)
            current_year += year_add
            current_month = adjusted_month

        # 处理月份前导数字（优先覆盖）
        month_match = re.search(r'(\d+|[一二三四五六七八九十]{1,3})月', normalized_input)
        if month_match:
            month_str = month_match.group(1)
            # 中文数字转阿拉伯
            month_num = int(month_str) if month_str.isdigit() else chinese_to_arabic(month_str)
            if 1 <= month_num <= 12 and month_num < current_month:
                # 年份进位
                current_year += 1
            current_month = month_num

        # 处理日期（月与日之间的数字）
        day_match = re.search(r'月(\d+|[一二三四五六七八九十]{1,3})日', normalized_input)
        if day_match:
            day_str = day_match.group(1)
            current_day = int(day_str) if day_str.isdigit() else chinese_to_arabic(day_str)

        # 构造最终日期（处理闰年等异常）
        try:
            parsed_date = datetime(current_year, current_month, current_day)
        except ValueError:
            last_day = calendar.monthrange(current_year, current_month)[1]
            parsed_date = datetime(current_year, current_month, min(current_day, last_day))
        return parsed_date.strftime('%Y-%m-%d')

    # 「有日无月」模式
    if re.search(r'(?<!月)(\d+|[一二三四五六七八九十]{1,3})日', normalized_input):
        # 提取日数字
        day_match = re.search(r'(?<!月)(\d+|[一二三四五六七八九十]{1,3})日', normalized_input)
        day_str = day_match.group(1)
        target_day = int(day_str) if day_str.isdigit() else chinese_to_arabic(day_str)
        
        # 获取当前日
        current_day = now.day
        
        # 逻辑判断
        if target_day < current_day:
            # 下个月处理（考虑跨年）
            new_month = current_month + 1
            new_year = current_year
            if new_month > 12:
                new_month = 1
                new_year += 1
        else:
            new_month = current_month
            new_year = current_year
        
        # 构造日期（处理非法日期）
        try:
            parsed_date = datetime(new_year, new_month, target_day)
        except ValueError:
            last_day = calendar.monthrange(new_year, new_month)[1]
            parsed_date = datetime(new_year, new_month, min(target_day, last_day))
        
        return parsed_date.strftime('%Y-%m-%d')

    # 「X点」模式
    if re.search(r'(?<!周)(?<!日)(?<!明天)(?<!后天)([一二三四五六七八九十]|\d+)时', normalized_input):
        return now.strftime('%Y-%m-%d')

    # 如果没有匹配到任何模式
    return llm(user_input)

def chinese_to_arabic(cn_num):
    # 增强中文数字转换
    cn_num_map = {
        '零':0, '一':1, '二':2, '三':3, '四':4,
        '五':5, '六':6, '七':7, '八':8, '九':9,
        '十':10, '十一':11, '十二':12, '十三':13,
        '十四':14, '十五':15, '十六':16, '十七':17,
        '十八':18, '十九':19, '二十':20, '二十一':21,
        '二十二':22, '二十三':23, '二十四':24, '二十五':25,
        '二十六':26, '二十七':27, '二十八':28, '二十九':29,
        '三十':30, '三十一':31
    }
    return cn_num_map.get(cn_num, 1)  # 默认返回1号

def llm(user_input):
    # 调用LLM进行处理
    messages = _load_prompt(user_input)
    time_json_str = non_stream_llm(messages)
    time_dict = json.loads(time_json_str)
    return time_dict.get('time', '')

def _load_prompt(user_input):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    prompt_path = os.path.join(current_dir, '..', 'prompts', 'extract_time.txt')
    with open(prompt_path, 'r', encoding='utf-8') as f:
        system_prompt = f.read()
        
    now = datetime.utcnow() + timedelta(hours=8)
    
    is_leap = calendar.isleap(now.year)
    if is_leap:
        year_type = '闰年'
    else:
        year_type = '平年'
            
    return [
        {"role": "system", "content": system_prompt.format(now.strftime('%Y-%m-%d'), year_type)}, 
        {"role": "user", "content": user_input}
    ]
