import os
import time
import requests
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

API_TOKEN = '8944690228:AAEweDN7IU2NbAkgZD16aSU1GXtWbu2X1aA'
VIRUSTOTAL_KEY = '9816d4bd0effaf4a95d8066b604af40031d9728ba37efc4f33215c667f8d45e3'
BASE_URL = f"https://api.telegram.org/bot{API_TOKEN}"

# Render o'chib qolmasligi uchun soxta veb-server
class SafeServer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(b"Bot is running actively!")

def run_web_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), SafeServer)
    server.serve_forever()

def get_updates(offset=None):
    try:
        url = f"{BASE_URL}/getUpdates?timeout=60"
        if offset: url += f"&offset={offset}"
        response = requests.get(url, timeout=65)
        if response.status_code == 200:
            try: return response.json()
            except ValueError: return None
    except: pass
    return None

def send_message(chat_id, text, reply_to_message_id=None):
    try:
        url = f"{BASE_URL}/sendMessage"
        payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown", "disable_web_page_preview": True}
        if reply_to_message_id: payload["reply_to_message_id"] = reply_to_message_id
        requests.post(url, json=payload, timeout=10)
    except: pass

def process_link_analysis(chat_id, message_id, url_to_check):
    try:
        vt_url = "https://www.virustotal.com/api/v3/urls"
        res = requests.post(vt_url, data={"url": url_to_check}, headers={"accept": "application/json", "x-apikey": VIRUSTOTAL_KEY, "content-type": "application/x-www-form-urlencoded"}, timeout=15)
        if res.status_code == 200:
            analysis_id = res.json()['data']['id']
            time.sleep(4)
            result_res = requests.get(f"https://www.virustotal.com/api/v3/analyses/{analysis_id}", headers={"x-apikey": VIRUSTOTAL_KEY}, timeout=15)
            if result_res.status_code == 200:
                stats = result_res.json()['data']['attributes']['stats']
                malicious, suspicious, harmless = stats['malicious'], stats['suspicious'], stats['harmless']
                report = f"🌐 **Havola Skriningi Yakunlandi**\n━━━━━━━━━━━━━━━━━━━━\n🔗 **URL:** {url_to_check}\n\n🔴 Zararli: *{malicious}*\n🟡 Shubhali: *{suspicious}*\n🟢 Xavfsiz: *{harmless}*\n━━━━━━━━━━━━━━━━━━━━\n"
                report += "❌ **DIQQAT:** Havola xavfli!" if malicious > 0 else "✅ Tizim xavf aniqlamadi."
                send_message(chat_id, report, message_id)
                return
    except: pass
    send_message(chat_id, "❌ Havolani tahlil qilishda xatolik.", message_id)

def process_file_analysis(chat_id, message_id, file_id, file_name):
    try:
        file_info = requests.get(f"{BASE_URL}/getFile?file_id={file_id}", timeout=10).json()
        if not file_info.get('ok'): return
        file_path = file_info['result']['file_path']
        file_response = requests.get(f"https://api.telegram.org/file/bot{API_TOKEN}/{file_path}", timeout=30)
        res = requests.post("https://www.virustotal.com/api/v3/files", headers={"accept": "application/json", "x-apikey": VIRUSTOTAL_KEY}, files={"file": (file_name, file_response.content)}, timeout=30)
        if res.status_code == 200:
            analysis_id = res.json()['data']['id']
            for _ in range(20):
                time.sleep(6)
                result_res = requests.get(f"https://www.virustotal.com/api/v3/analyses/{analysis_id}", headers={"x-apikey": VIRUSTOTAL_KEY}, timeout=15)
                if result_res.status_code == 200:
                    data = result_res.json()['data']['attributes']
                    if data['status'] == "completed":
                        stats = data['stats']
                        malicious, suspicious, harmless = stats['malicious'], stats['suspicious'], stats['harmless']
                        report = f"📦 **Fayl Tahlili Yakunlandi**\n━━━━━━━━━━━━━━━━━━━━\n🗂️ **Nomi:** `{file_name}`\n\n🔴 Zararli: *{malicious}*\n🟡 Shubhali: *{suspicious}*\n🟢 Xavfsiz: *{harmless}*\n━━━━━━━━━━━━━━━━━━━━\n"
                        report += "🚨 **XAVFLI!** Uni o'rnatmang!" if malicious > 0 else "🛡️ **TOZA.** Fayl xavfsiz."
                        send_message(chat_id, report, message_id)
                        return
    except: pass
    send_message(chat_id, "❌ Faylni skanerlashda xatolik yuz berdi.", message_id)

def main_bot():
    last_update_id = None
    while True:
        try:
            updates = get_updates(last_update_id)
            if updates and "result" in updates:
                for update in updates["result"]:
                    last_update_id = update["update_id"] + 1
                    if "message" in update:
                        message = update["message"]
                        chat_id, message_id = message["chat"]["id"], message["message_id"]
                        if "text" in message:
                            text = message["text"]
                            if text in ['/start', '/help']:
                                # Siz so'ragan chiroyli start matni
                                start_text = (
                                    "🛡️ **Antivirus Bot** — qurilmangizni viruslar va zararli fayllardan himoya qiluvchi aqlli bot.\n\n"
                                    "Fayllarni tezkor tekshiradi, xavfli dasturlarni aniqlaydi va xavfsizlik bo‘yicha tavsiyalar beradi.\n\n"
                                    "📂 **Fayl skanerlash**\n"
                                    "⚡ **Tezkor tekshiruv**\n"
                                    "🔒 **Kuchli himoya**\n"
                                    "🤖 **24/7 avtomatik nazorat**\n\n"
                                    "Qurilmangiz xavfsizligi — bizning ustuvor vazifamiz!"
                                )
                                send_message(chat_id, start_text, message_id)
                            elif text.startswith(('http://', 'https://')):
                                send_message(chat_id, "🔍 Havola tahlil qilinmoqda...", message_id)
                                threading.Thread(target=process_link_analysis, args=(chat_id, message_id, text)).start()
                        elif "document" in message:
                            doc = message["document"]
                            file_name = doc.get("file_name", "fayl")
                            if doc.get("file_size", 0) > 33554432:
                                send_message(chat_id, "⚠️ Maksimal hajm: **32 MB**.", message_id)
                                continue
                            send_message(chat_id, f"📥 **{file_name}** qabul qilindi. Skanerlanmoqda...", message_id)
                            threading.Thread(target=process_file_analysis, args=(chat_id, message_id, doc["file_id"], file_name)).start()
            time.sleep(0.5)
        except: time.sleep(5)

if __name__ == '__main__':
    threading.Thread(target=run_web_server, daemon=True).start()
    main_bot()