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
                console.log("KURO_NAV:/__back__");
            } else {
                console.log("KURO_NAV:" + (href.startsWith("/") ? href : "/" + href));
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
                console.log("KURO_POST:" + action + "?" + params);
            } else {
                let target = action.startsWith("/") ? action : "/";
                console.log("KURO_NAV:" + target + "?" + params);
            }
        });
        </script>
        """
        return "data:text/html;charset=utf-8," + urllib.parse.quote(html_content + bridge_js)

    def on_console(e):
        msg = getattr(e, "message", None) or str(getattr(e, "data", ""))
        if msg.startswith("KURO_NAV:"):
            route = msg.replace("KURO_NAV:", "", 1) or "/"
            if route == "/__back__":
                res = client.get("/", follow_redirects=True)
                current_path[0] = "/"
            else:
                res = client.get(route, follow_redirects=True)
                current_path[0] = route
            wv.url = render_response(res)
            wv.update()
        elif msg.startswith("KURO_POST:"):
            rest = msg.replace("KURO_POST:", "", 1)
            action, _, query = rest.partition("?")
            if action == "__CURRENT__" or not action.startswith("/"):
                action = current_path[0].split("?")[0]
            data_dict = dict(urllib.parse.parse_qsl(query))
            res = client.post(action, data=data_dict, follow_redirects=True)
            current_path[0] = action
            wv.url = render_response(res)
            wv.update()

    wv = fwv.WebView(
        url=render_response(client.get("/")),
        expand=True,
        on_console_message=on_console
    )
    page.add(wv)

ft.run(main)
