from dotenv import load_dotenv
from openai import OpenAI
import os
# import base64
import json
# import wave
# import dashscope
# from dashscope.audio.tts_v2 import *
# import asyncio

dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path)
# model = "cosyvoice-v2"
# voice = "longxiaochun_v2"
# dashscope.api_key = os.getenv("CHAT_API_KEY")
chat_model_name = os.getenv("CHAT_MODEL_NAME")
api_key = os.getenv("CHAT_API_KEY")
base_url = os.getenv("CHAT_BASE_URL")

# class Callback(ResultCallback):
#     def __init__(self):
#         self.queue = asyncio.Queue()
    
#     def on_open(self):
#         pass
    
#     def on_close(self):
#         self.queue.put_nowait(None)  # 发送哨兵值，通知消费者协程停止
    
#     def on_data(self, data: bytes) -> None:
#         if data:
#             self.queue.put_nowait(data)

#     def on_error(self, message) -> None:
#         print(f"SpeechSynthesizer error: {message}")

# async def stream_llm(messages: list):
#     callback = Callback()
#     synthesizer = SpeechSynthesizer(
#         model=model,
#         voice=voice,
#         format=AudioFormat.PCM_22050HZ_MONO_16BIT,
#         callback=callback,
#     )
    
#     client = OpenAI(api_key=api_key, base_url=base_url)
    
#     # 创建队列，协调文本和音频的发送
#     output_queue = asyncio.Queue()
    
#     # --- 任务1: 从回调中获取音频并放入输出队列 ---
#     async def audio_consumer():
#         while True:
#             audio_data = await callback.queue.get()
#             if audio_data is None:  # 哨兵值表示结束
#                 break
#             audio_base64 = base64.b64encode(audio_data).decode('utf-8')
#             await output_queue.put(f"data: {{\"type\": \"audio\", \"content\": \"{audio_base64}\"}}\n\n")
#         # 音频流结束后，通知主流程结束
#         await output_queue.put(None)
    
#     # --- 任务2: 从LLM获取文本，发送给TTS，并放入输出队列 ---
#     async def text_producer():
#         request_params = {
#             "model": chat_model_name,
#             "stream": True,
#             "top_p": 0.8,
#             "temperature": 0.3,
#             "messages": messages
#         }
        
#         try:
#             responses = client.chat.completions.create(**request_params)
#             for response in responses:
#                 content = response.choices[0].delta.content
#                 if content:
#                     synthesizer.streaming_call(content)  # 非阻塞地调用TTS
#                     await output_queue.put(f"data: {{\"type\": \"text\", \"content\": \"{content}\"}}\n\n")
#         finally:
#             synthesizer.streaming_complete()  # 文本生成结束后，通知TTS合成结束，触发 callback.on_close()
    
#     asyncio.create_task(audio_consumer())  # 消费音频数据
#     asyncio.create_task(text_producer())    # 生产文本数据并触发TTS
    
#     while True:
#         item = await output_queue.get()
#         if item:
#             yield item
#         else:
#             yield f"data: {{\"type\": \"end\"}}\n\n"
    
async def stream_llm(messages: list):
    client = OpenAI(api_key=api_key, base_url=base_url)
    responses = client.chat.completions.create(
        model = chat_model_name,
        stream = True,
        top_p = 0.8,
        temperature = 0.3,
        messages = messages
    )
    for response in responses:
        yield response
    
def non_stream_llm(messages: list):
    client = OpenAI(api_key=api_key, base_url=base_url)
    response = client.chat.completions.create(
        model = chat_model_name,
        response_format = {"type": "json_object"},
        messages = messages
    )
    content = response.choices[0].message.content
    return content if isinstance(content, str) else json.dumps(content)
