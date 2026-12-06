import flet as ft
import flet_webview as fwv
import urllib.parse
from app import app

client = app.test_client()

def main(page: ft.Page):
    page.title = "KuroScroll"
    page.padding = 0
    page.bgcolor = "#09090d"
    current_path = ["/"]

    def render_response(res):
        html_content = res.data.decode("utf-8")
        bridge_js = """
        <script>
        document.addEventListener("click", function(e) {
            let a = e.target.closest("a");
            if (!a) return;
            let href = a.getAttribute("href");
            if (!href) return;
            e.preventDefault();
            if (href.startsWith("javascript")) {
                window.location.href = "https://kuro.app__";
            } else {
                window.location.href = "https://kuro.app" + (href.startsWith("/") ? href : "/" + href);
            }
        });
        document.addEventListener("submit", function(e) {
            e.preventDefault();
            let form = e.target;
            let fd = new FormData(form);
            let params = new URLSearchParams(fd).toString();
            let action = form.getAttribute("action") || "__CURRENT__";
            let method = (form.getAttribute("method") || "GET").toUpperCase();
            if (method === "POST") {
                window.location.href = "https://kuro.app__" + action + "?" + params;
            } else {
                let target = action.startsWith("/") ? action : "/";
                window.location.href = "https://kuro.app" + target + "?" + params;
            }
        });
        </script>
        """
        return "data:text/html;charset=utf-8," + urllib.parse.quote(html_content + bridge_js)

    def handle_navigation(raw_url):
        if not raw_url or not raw_url.startswith("https://kuro.app"):
            return
        route = raw_url.replace("https://kuro.app", "", 1) or "/"
        if route == "/__back__":
            res = client.get("/", follow_redirects=True)
            current_path[0] = "/"
        elif route.startswith("/__post__"):
            rest = route.replace("/__post__", "", 1)
            action, _, query = rest.partition("?")
            if action == "__CURRENT__" or not action.startswith("/"):
                action = current_path[0].split("?")[0]
            data_dict = dict(urllib.parse.parse_qsl(query))
            res = client.post(action, data=data_dict, follow_redirects=True)
            current_path[0] = action
        else:
            res = client.get(route, follow_redirects=True)
            current_path[0] = route
        wv.url = render_response(res)
        wv.update()

    def on_nav(e):
        u = getattr(e, "url", None) or str(getattr(e, "data", ""))
        handle_navigation(u)

    wv = fwv.WebView(
        url=render_response(client.get("/")),
        expand=True,
        on_url_change=on_nav,
        on_page_started=on_nav
    )
    page.add(wv)

ft.run(main)
