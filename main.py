import requests
import json
import dotenv
import time
import os
from ollama import Client
dotenv.load_dotenv()

TOKEN = os.getenv('BOT_TOKEN')
AI_API = os.getenv('OLLAMA_API')
URL = f'https://api.telegram.org/bot{TOKEN}/'
MODEL_LIST = [
    {'name':'deepseek-v3.1','model':'deepseek-v3.1:671b-cloud'},
    {'name':'gpt-oss-20b','model':'gpt-oss:20b-cloud'},
    {'name':'gpt-oss-120b','model':'gpt-oss:120b-cloud'},
    {'name':'kimi-k2','model':'kimi-k2:1t-cloud'},
    {'name':'qwen3-coder','model':'qwen3-coder:480b-cloud'},
    {'name':'glm-4.6','model':'glm-4.6:cloud'},
]

MODEL = {}
CHAT_HISTORY = {}
client = Client(
    host="https://ollama.com",
    headers={'Authorization': f'Bearer {AI_API}'}
)

def ChangeModel(chat_id):
    print(chat_id, "change")
    

def KeyBoardModel(chat_id):
    keyboard = {
    "inline_keyboard": []
    }
    for model in MODEL_LIST:
        button = {
            "text": model['name'],
            "callback_data": model['model']
        }
        keyboard["inline_keyboard"].append([button])
    data = {
        "chat_id": chat_id,
        "text": "เลือกโมเดลที่ต้องการใช้:",
        "reply_markup": keyboard
    }

    requests.post(URL + 'sendMessage', json=data)


def CallBack(model_name, chat_id, message_id):
    if chat_id not in MODEL:
        MODEL[chat_id] = MODEL_LIST[-1]['model']
    print('Model Change')
    for m in MODEL_LIST:
        if m['model'] == model_name:
            MODEL[chat_id] = m['model']
            SendEditMessageText(chat_id, message_id,f"🤖: เปลี่ยนโมเดลแชทบอทเป็น {m['name']}" )

def KeyboardMenu(chat_id):
    keyboard = {
        "keyboard":[
            ['/model']
        ],
        "resize_keyboard":True,
        "one_time_keyboard":False
    }
    data = {
        'chat_id': chat_id,
        'text': 'เลือกเมนูที่ต้องการ',
        'reply_markup':json.dumps(keyboard),
    }
    requests.post(URL + 'sendMessage', json=data)

def ChatByAi(chat_id, text):
    if chat_id not in CHAT_HISTORY:
        CHAT_HISTORY[chat_id] = []
    if chat_id not in MODEL:
        MODEL[chat_id] = MODEL_LIST[-2]['model']
    
    #messages = [{'role': 'user', 'content': text}]
    CHAT_HISTORY[chat_id].append({'role': 'user', 'content': text})
    full_reply = ""
    message_id = SendMessage(chat_id,'กำลังตอบกลับ...')
    
    for part in client.chat(model=MODEL[chat_id], messages=CHAT_HISTORY[chat_id], stream=True):
        if "message" in part and "content" in part["message"]:
            full_reply += part["message"]["content"]
        else:
            print('Error')
    CHAT_HISTORY[chat_id].append({'role': 'assistant', 'content': full_reply})
    #SendMessage(chat_id, full_reply)
    SendEditMessageText(chat_id, message_id, full_reply)
    
def GetRespone(method, params):
    res = requests.get(URL + method, params=params)
    if res.status_code != 404:
        return res

def SendEditMessageText(chat_id, message_id, text):

    data = {
        'chat_id':f'{chat_id}',
        'message_id': f'{message_id}',
        'text': f'🤖: {text}'
    }
    requests.post(URL+'editMessageText', data=data)

def SendMessage(chat_id, text):
    url_send = URL + 'sendMessage'
    data = {'chat_id': f'{chat_id}', 'text': '🤖: '+text}
    r = requests.post(url_send, data=data).json()
    return r['result']['message_id']

def GetUpdate(offset=None):
    params = {'timeout':100, 'offset':offset}
    res = GetRespone('getUpdates',params)
    return res.json()
def main():
    last_update_id = None
    print("Bot Started")
    while True:
        updates = GetUpdate(last_update_id)
        if 'result' in updates:
            for update in updates['result']:
                if "callback_query" in update:
                    cq = update["callback_query"]
                    data = cq["data"]
                    chat_id = cq["message"]["chat"]["id"]
                    message_id = cq["message"]["message_id"]
                    print("Callback Data:", data)
                    CallBack(data, chat_id,message_id)
                    last_update_id = update['update_id'] + 1
                    continue
                message = update.get('message')
                if not message :
                    continue
                chat_id = message.get('chat').get('id')
                message_id = message.get('message_id')
                text = message.get('text')
                print(chat_id,text)
                
                

                if not chat_id:
                    continue
                if text == '/start':
                    if chat_id not in MODEL:
                        MODEL[chat_id] = MODEL_LIST[-2]['model']
                    welcome_text = (
                        "สวัสดีครับ 👋\n\n"
                        "ผมคือ AI Bot ของคุณ!\n"
                        "คุณสามารถถามอะไรผมก็ได้ หรือเลือกจากเมนูด้านล่าง\n"
                        "ตัวอย่างคำสั่ง:\n"
                        "/start - แสดงข้อความนี้\n"
                        "/model - เลือก AI Model ที่จะใช้\n"
                        "พิมพ์ข้อความอะไรก็ได้เพื่อเริ่มสนทนาหรือ"
                    )
                    SendMessage(chat_id, welcome_text)
                    #KeyboardMenu(updates['result'][-1]['message']['chat']['id'])
                elif text == '/model':
                    KeyBoardModel(chat_id)
                else:
                    ChatByAi(chat_id,text)

                last_update_id = update['update_id'] + 1
        time.sleep(1)
if __name__ == '__main__':
    main()
