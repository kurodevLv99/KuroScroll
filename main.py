import flet as ft
import threading
import time
from app import app

def run_flask():
    app.run(host="127.0.0.1", port=5000, use_reloader=False)

def main(page: ft.Page):
    page.title = "KuroScroll"
    page.padding = 0
    page.bgcolor = "#09090d"
    
    # تشغيل سيرفر التطبيق المحلي في الخلفية
    threading.Thread(target=run_flask, daemon=True).start()
    time.sleep(1.5)
    
    # عرض التطبيق بملء الشاشة
    wv = ft.WebView(
        url="http://127.0.0.1:5000",
        expand=True,
        javascript_enabled=True
    )
    page.add(wv)

ft.app(target=main)
