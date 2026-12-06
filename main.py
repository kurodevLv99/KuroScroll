import flet as ft
import flet_webview as fwv
import urllib.parse
from app import app

# استخدام عميل اختبار Flask الداخلي لتوليد الصفحات مباشرة بدون فتح منفذ HTTP محظور
client = app.test_client()

def main(page: ft.Page):
    page.title = "KuroScroll"
    page.padding = 0
    page.bgcolor = "#09090d"

    def get_page_data_url(path="/"):
        res = client.get(path)
        html_content = res.data.decode("utf-8")
        # حقن سكربت لاعتراض النقرات والنماذج وتشغيلها عبر بايثون مباشرة
        bridge_js = """
        <script>
        document.addEventListener('click', function(e) {
            let a = e.target.closest('a');
            if (a && a.getAttribute('href') && !a.getAttribute('href').startsWith('javascript')) {
                e.preventDefault();
                window.location.hash = 'NAV:' + a.getAttribute('href');
            }
        });
        document.addEventListener('submit', function(e) {
            e.preventDefault();
            let form = e.target;
            let fd = new FormData(form);
            let params = new URLSearchParams(fd).toString();
            let action = form.getAttribute('action') || window.location.pathname;
            let method = (form.getAttribute('method') || 'GET').toUpperCase();
            window.location.hash = 'FORM:' + method + ':' + action + ':' + params;
        });
        </script>
        """
        full_html = html_content + bridge_js
        return "data:text/html;charset=utf-8," + urllib.parse.quote(full_html)

    def on_url_change(e):
        url = e.data
        if "#NAV:" in url:
            target = urllib.parse.unquote(url.split("#NAV:")[1])
            wv.url = get_page_data_url(target)
            wv.update()
        elif "#FORM:" in url:
            parts = urllib.parse.unquote(url.split("#FORM:")[1]).split(":", 2)
            method, action, params = parts[0], parts[1], parts[2]
            if method == "POST":
                data_dict = dict(urllib.parse.parse_qsl(params))
                res = client.post(action, data=data_dict, follow_redirects=True)
            else:
                res = client.get(f"{action}?{params}", follow_redirects=True)
            wv.url = get_page_data_url("/")
            wv.update()

    wv = fwv.WebView(
        url=get_page_data_url("/"),
        expand=True,
        on_url_change=on_url_change
    )
    page.add(wv)

ft.run(main)
