import requests
import json

def get_song_url(phone_number, suitable_recipients):
    url = "https://api.coze.cn/v3/chat"

    headers = {
        "Authorization": "Bearer pat_22c9IoFGYXqe06tixjot7aZ4cWblLlvP2H258Okgyduf0RNDsaOXxa02uwLU52ui",
        "Content-Type": "application/json"
    }

    data = {
        "bot_id": "7502378371624779785",
        "user_id": phone_number,
        "stream": True,
        "additional_messages": [
            {
                "role": "user",
                "content": f'送给{suitable_recipients}的歌'
            }
        ]
    }
    
    response = requests.post(url, headers=headers, json=data)
    
    if response.status_code == 200:
        for line in response.iter_lines():
            line = line.decode('utf-8')
            if line.startswith('data:'):
                json_str = line[5:].strip()
                data_dict = json.loads(json_str)
                if data_dict.get('type') == 'tool_response':
                    content_json_str = data_dict.get('content')
                    content_dict = json.loads(content_json_str)
                    AudioUrl = content_dict['data']['SongDetail']['AudioUrl']
                    return AudioUrl

AudioUrl = get_song_url('123', '妈妈')
print(AudioUrl)
