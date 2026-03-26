import telebot, requests, re, time, random, string, os
from telebot import types
from flask import Flask
from threading import Thread

# --- 1. GIỮ SÓNG ---
app = Flask('')
@app.route('/')
def home(): return "Bot Live!"

def run():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# --- 2. CẤU HÌNH ---
TOKEN = '8697569916:AAEANX2H0cfXIUF67HPpTU0MDgRXwNrvNqs'
bot = telebot.TeleBot(TOKEN)
API_MAIL = "https://api.mail.tm"
user_storage = {} # Lưu tạm token mail của từng người

def rand_str(length=10):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

# --- 3. MENU 2 NÚT RIÊNG BIỆT ---
def main_menu():
    markup = types.InlineKeyboardMarkup(row_width=1)
    btn_mail = types.InlineKeyboardButton("📧 1. LẤY MAIL MỚI", callback_data="get_mail")
    btn_otp = types.InlineKeyboardButton("🔍 2. QUÉT MÃ OTP", callback_data="scan_otp")
    markup.add(btn_mail, btn_otp)
    return markup

@bot.message_handler(commands=['start', 'menu'])
def start(message):
    bot.reply_to(message, "🧙‍♂️ Chào ba! Chọn bước đi nè:", reply_markup=main_menu())

# --- 4. XỬ LÝ ---
@bot.callback_query_handler(func=lambda call: True)
def handle(call):
    cid = call.message.chat.id
    
    # BƯỚC 1: LẤY MAIL
    if call.data == "get_mail":
        bot.send_message(cid, "🔄 Đang tạo mail mới...")
        try:
            res_dom = requests.get(f"{API_MAIL}/domains").json()
            domain = res_dom['hydra:member'][0]['domain']
            email = f"{rand_str()}@{domain}"
            password = "minhdeptrai"
            
            requests.post(f"{API_MAIL}/accounts", json={"address": email, "password": password})
            tk_res = requests.post(f"{API_MAIL}/token", json={"address": email, "password": password}).json()
            
            # Lưu lại token mail vào bộ nhớ để tí nữa quét
            user_storage[cid] = tk_res['token']
            
            bot.send_message(cid, f"✅ Mail của ba:\n`{email}`\n(Chạm để copy rồi điền vào app đi, xong quay lại đây bấm Quét mã)", parse_mode="Markdown", reply_markup=main_menu())
        except:
            bot.send_message(cid, "❌ Lỗi tạo mail rồi ba ơi!")

    # BƯỚC 2: QUÉT OTP
    elif call.data == "scan_otp":
        if cid not in user_storage:
            return bot.send_message(cid, "⚠️ Ba chưa lấy mail mà? Bấm nút 1 trước đi!", reply_markup=main_menu())
        
        bot.send_message(cid, "⌛ Đang canh OTP về (Quét trong 60s)...")
        token_mail = user_storage[cid]
        headers = {"Authorization": f"Bearer {token_mail}"}
        
        for _ in range(12): # Quét 12 lần, mỗi lần cách nhau 5s
            time.sleep(5)
            try:
                res_msg = requests.get(f"{API_MAIL}/messages", headers=headers).json()
                if res_msg['hydra:member']:
                    msg_id = res_msg['hydra:member'][0]['id']
                    mail_text = requests.get(f"{API_MAIL}/messages/{msg_id}", headers=headers).json()['text']
                    otp = re.findall(r'\d{6}', mail_text)
                    if otp:
                        return bot.send_message(cid, f"🔢 MÃ OTP ĐÂY: `{otp[0]}`", parse_mode="Markdown", reply_markup=main_menu())
            except: pass
        
        bot.send_message(cid, "❌ Hết 60s vẫn chưa thấy mã. Ba kiểm tra lại xem điền đúng mail chưa nha.", reply_markup=main_menu())

if __name__ == "__main__":
    Thread(target=run).start()
    bot.polling(none_stop=True)
