import flet as ft
import flet_webview as fwv
import threading
import time
from app import app

def run_flask():
    app.run(host="127.0.0.1", port=5000, use_reloader=False)

def main(page: ft.Page):
    page.title = "KuroScroll"
    page.padding = 0
    page.bgcolor = "#09090d"
    
    threading.Thread(target=run_flask, daemon=True).start()
    time.sleep(1.5)
    
    wv = fwv.WebView(
        url="http://127.0.0.1:5000",
        expand=True
    )
    page.add(wv)

ft.run(main)
