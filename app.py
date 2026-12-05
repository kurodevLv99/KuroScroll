import os, sqlite3, requests
from flask import Flask, render_template_string, request, send_from_directory, redirect, url_for, session
from bs4 import BeautifulSoup
from urllib.parse import urljoin, quote

app = Flask(__name__)
app.secret_key = "kuroscroll_pro_rgb_secret"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LIBRARY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "KuroScroll_Library")
DB_PATH = os.path.join(BASE_DIR, "users_data.db")
os.makedirs(LIBRARY_DIR, exist_ok=True)

SOURCE_URL = "https://starzmanga.net"
HEADERS = {"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT, read_count INTEGER DEFAULT 0)")
    conn.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, username TEXT, manga_title TEXT, chapter_name TEXT, chapter_url TEXT, UNIQUE(username, manga_title))")
    conn.execute("CREATE TABLE IF NOT EXISTS favorites (id INTEGER PRIMARY KEY, username TEXT, manga_title TEXT, manga_url TEXT, manga_img TEXT, UNIQUE(username, manga_title))")
    try:
        conn.execute("ALTER TABLE users ADD COLUMN read_count INTEGER DEFAULT 0")
    except:
        pass
    conn.commit()
    conn.close()

init_db()

def get_rank(count):
    if count >= 50: return "👑 إمبراطور المانهوا"
    if count >= 20: return "⚔️ صياد رتبة S"
    if count >= 5: return "🔥 قارئ محترف"
    return "🌱 قارئ مبتدئ"

CSS = """
<style>
    @keyframes rgb { 0%{border-color:#ff0055;box-shadow:0 0 12px #ff005566;} 33%{border-color:#00ffcc;box-shadow:0 0 12px #00ffcc66;} 66%{border-color:#7000ff;box-shadow:0 0 12px #7000ff66;} 100%{border-color:#ff0055;box-shadow:0 0 12px #ff005566;} }
    @keyframes rgbTxt { 0%{color:#ff0055;} 33%{color:#00ffcc;} 66%{color:#b537f2;} 100%{color:#ff0055;} }
    body { background:#09090d; color:#fff; font-family:sans-serif; margin:0; padding:15px; }
    .nav { display:flex; justify-content:space-between; align-items:center; padding:12px; background:#14141e; border-radius:14px; border:1.5px solid #ff0055; animation:rgb 6s infinite linear; margin-bottom:15px; }
    .logo { font-size:20px; font-weight:900; text-decoration:none; animation:rgbTxt 6s infinite linear; }
    .btn { background:#1e1e2e; color:#fff; padding:7px 11px; border-radius:9px; text-decoration:none; font-size:12px; font-weight:bold; border:1px solid #2f2f45; white-space:nowrap; cursor:pointer; }
    .tabs { display:flex; gap:8px; overflow-x:auto; padding-bottom:10px; margin-bottom:12px; }
    .search { display:flex; gap:8px; margin-bottom:14px; }
    input { flex:1; padding:12px; border-radius:10px; border:1.5px solid #2a2a3d; background:#13131c; color:#fff; outline:none; }
    input:focus { animation:rgb 4s infinite linear; }
    button { padding:12px 18px; background:linear-gradient(45deg,#ff0055,#7000ff); color:#fff; border:none; border-radius:10px; font-weight:bold; cursor:pointer; }
    .grid { display:grid; grid-template-columns:repeat(2,1fr); gap:12px; }
    .card { background:#13131c; border-radius:12px; overflow:hidden; text-decoration:none; color:#fff; display:flex; flex-direction:column; border:1.5px solid #252538; }
    .card:hover { animation:rgb 3s infinite linear; }
    .card img { width:100%; height:210px; object-fit:cover; }
    .card-t { padding:9px; font-size:13px; font-weight:bold; text-align:center; }
    .pager { display:flex; justify-content:space-between; align-items:center; margin-top:20px; padding:12px; background:#14141e; border-radius:12px; border:1px solid #2f2f45; }
    .row { display:flex; justify-content:space-between; align-items:center; background:#13131c; padding:12px; border-radius:10px; margin-bottom:9px; border:1px solid #252538; }
    .act { padding:6px 10px; border-radius:7px; text-decoration:none; font-size:12px; font-weight:bold; margin-right:4px; }
    .box { background:#13131c; padding:20px; border-radius:15px; border:1.5px solid #ff0055; animation:rgb 6s infinite linear; max-width:380px; margin:25px auto; }
</style>
"""

HOME = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>KuroScroll Pro</title>""" + CSS + """</head><body>
<div class="nav"><a href="/" class="logo">⚡ KuroScroll</a><div><a href="/offline" class="btn">📚 مكتبتي</a> {% if user %}<a href="/profile" class="btn" style="color:#00ffcc;border-color:#00ffcc;">👤 {{ user }}</a>{% else %}<a href="/login" class="btn" style="background:linear-gradient(45deg,#ff0055,#7000ff);border:none;">🔑 دخول</a>{% endif %}</div></div>
<form class="search" method="GET" action="/"><input type="text" name="q" placeholder="ابحث في آلاف المانغا والمانهوا..." value="{{ q }}"><button type="submit">بحث</button></form>
<div class="tabs">
    <a href="/?tab=alphabet" class="btn" style="{% if tab=='alphabet' %}border-color:#00ffcc;color:#00ffcc;{% endif %}">📚 الكل</a>
    <a href="/?tab=latest" class="btn" style="{% if tab=='latest' %}border-color:#00ffcc;color:#00ffcc;{% endif %}">🔥 الأحدث</a>
    <a href="/?tab=rating" class="btn" style="{% if tab=='rating' %}border-color:#00ffcc;color:#00ffcc;{% endif %}">⭐ الأعلى تقييماً</a>
    <a href="/?tab=views" class="btn" style="{% if tab=='views' %}border-color:#00ffcc;color:#00ffcc;{% endif %}">👑 الأكثر شهرة</a>
    <a href="/?tab=new-manga" class="btn" style="{% if tab=='new-manga' %}border-color:#00ffcc;color:#00ffcc;{% endif %}">🆕 المضافة حديثاً</a>
</div>
{% if msg %}<p style="background:#00ffcc22;border:1px solid #00ffcc;color:#00ffcc;padding:9px;border-radius:9px;text-align:center;font-weight:bold;">{{ msg }}</p>{% endif %}
<h3 style="margin-top:0;">{{ sec_title }} (صفحة {{ page }})</h3>
<div class="grid">{% for m in items %}<a href="/details?url={{ m.url }}&img={{ m.img_q }}" class="card"><img src="{{ m.img }}" loading="lazy"><div class="card-t">{{ m.title }}</div></a>{% endfor %}</div>
<div class="pager">
    {% if page > 1 %}<a href="/?tab={{ tab }}&q={{ q }}&page={{ page - 1 }}" class="btn">➡️ السابقة</a>{% else %}<span></span>{% endif %}
    <span style="color:#00ffcc;font-weight:bold;">صفحة {{ page }}</span>
    <a href="/?tab={{ tab }}&q={{ q }}&page={{ page + 1 }}" class="btn" style="background:linear-gradient(45deg,#ff0055,#7000ff);border:none;">التالية ⬅️</a>
</div></body></html>"""

AUTH = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>{{ mode }}</title>""" + CSS + """</head><body>
<div class="nav"><a href="/" class="logo">⚡ KuroScroll</a><a href="/" class="btn">🔙 الرئيسية</a></div>
<div class="box"><h2 style="text-align:center;margin-top:0;animation:rgbTxt 5s infinite linear;">{{ mode }}</h2>
{% if err %}<p style="color:#ff0055;text-align:center;font-size:13px;">{{ err }}</p>{% endif %}
<form method="POST"><input type="text" name="username" placeholder="اسم المستخدم" required style="width:100%;box-sizing:border-box;margin-bottom:10px;"><input type="password" name="password" placeholder="كلمة المرور" required style="width:100%;box-sizing:border-box;margin-bottom:14px;"><button type="submit" style="width:100%;">{{ mode }}</button></form>
<p style="text-align:center;margin-top:14px;font-size:13px;">{% if is_login %}ليس لديك حساب؟ <a href="/register" style="color:#00ffcc;">إنشاء حساب</a>{% else %}لديك حساب؟ <a href="/login" style="color:#00ffcc;">تسجيل الدخول</a>{% endif %}</p></div></body></html>"""

PROFILE = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>حسابي</title>""" + CSS + """</head><body>
<div class="nav"><a href="/" class="btn">🔙 الرئيسية</a><span class="logo">👤 {{ user }}</span><a href="/logout" class="btn" style="color:#ff0055;">خروج</a></div>
<div class="box" style="margin:10px auto;text-align:center;">
    <div style="font-size:18px;font-weight:bold;color:#00ffcc;">{{ rank }}</div>
    <div style="font-size:13px;color:#a4b0be;margin-top:5px;">الفصول المقروءة: <strong style="color:#fff;">{{ count }}</strong> فصل</div>
</div>
<h3 style="color:#ff0055;">❤️ قائمة المفضلة:</h3>
{% if favs %}<div class="grid" style="margin-bottom:20px;">{% for f in favs %}<a href="/details?url={{ f[1] }}&img={{ f[2] }}" class="card"><img src="{{ f[3] }}"><div class="card-t">{{ f[0] }}</div></a>{% endfor %}</div>{% else %}<p style="color:#747d8c;font-size:13px;">لم تضف أي مانغا للمفضلة بعد.</p>{% endif %}
<h3 style="color:#00ffcc;">🕒 سجل القراءة:</h3>
{% if records %}{% for r in records %}<div class="row"><div><div style="font-weight:bold;">{{ r[0] }}</div><div style="font-size:12px;color:#00ffcc;margin-top:3px;">آخر فصل: {{ r[1] }}</div></div><a href="/read_online?url={{ r[2] }}&m_title={{ r[0] }}&c_name={{ r[1] }}" class="act" style="background:linear-gradient(45deg,#ff0055,#7000ff);color:#fff;">▶️ إكمال</a></div>{% endfor %}{% else %}<p style="color:#747d8c;font-size:13px;">لا يوجد سجل قراءة بعد.</p>{% endif %}</body></html>"""

DETAILS = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>{{ title }}</title>""" + CSS + """</head><body>
<div class="nav"><a href="/" class="btn">🔙 الرئيسية</a><a href="/offline" class="btn">📚 مكتبتي</a></div>
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:15px;">
    <h2 style="animation:rgbTxt 5s infinite linear;margin:0;font-size:19px;">{{ title }}</h2>
    <a href="/fav?title={{ title }}&url={{ m_url }}&img={{ m_img }}" class="btn" style="background:#ff0055;border:none;">❤️ مفضلة</a>
</div>
<h3>📑 الفصول المتاحة ({{ chapters|length }}):</h3>
{% for c in chapters %}<div class="row"><span>{{ c.name }}</span><div><a href="/read_online?url={{ c.url }}&m_title={{ title }}&c_name={{ c.name }}&m_url={{ m_url }}" class="act" style="background:linear-gradient(45deg,#ff0055,#7000ff);color:#fff;">👁️ قراءة</a><a href="/save?url={{ c.url }}&name={{ title }}_{{ c.name }}" class="act" style="background:#00ffcc;color:#000;">⬇️ حفظ</a></div></div>{% endfor %}</body></html>"""

READER = """<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<style>
body{background:#000;margin:0;text-align:center;font-family:sans-serif;}
#prog{position:fixed;top:0;left:0;height:4px;background:linear-gradient(90deg,#ff0055,#00ffcc,#7000ff);width:0%;z-index:999;}
.bar{position:sticky;top:0;background:rgba(9,9,13,0.92);padding:10px;display:flex;justify-content:space-between;align-items:center;color:#fff;border-bottom:1px solid #ff0055;z-index:99;}
.rbtn{background:linear-gradient(45deg,#ff0055,#7000ff);color:#fff;text-decoration:none;padding:6px 12px;border-radius:8px;font-weight:bold;font-size:12px;border:none;cursor:pointer;}
img{width:100%;max-width:800px;display:block;margin:0 auto;}
.foot{padding:20px;display:flex;justify-content:space-around;background:#0f0f17;margin-top:10px;}
</style></head><body>
<div id="prog"></div>
<div class="bar">
    <a href="javascript:history.back()" class="rbtn">🔙 رجوع</a>
    <span style="font-size:13px;max-width:45%;overflow:hidden;white-space:nowrap;">{{ title }}</span>
    <button onclick="toggleScroll()" id="scBtn" class="rbtn" style="background:#00ffcc;color:#000;">⏬ تمرير تلقائي</button>
</div>
{% for i in imgs %}<img src="{{ i }}" loading="lazy">{% endfor %}
<div class="foot">
    {% if prev_u %}<a href="/read_online?url={{ prev_u }}&m_title={{ m_title }}&c_name=الفصل_السابق&m_url={{ m_url }}" class="rbtn">➡️ الفصل السابق</a>{% endif %}
    {% if next_u %}<a href="/read_online?url={{ next_u }}&m_title={{ m_title }}&c_name=الفصل_التالي&m_url={{ m_url }}" class="rbtn">الفصل التالي ⬅️</a>{% endif %}
</div>
<script>
window.onscroll = function() {
    var winScroll = document.body.scrollTop || document.documentElement.scrollTop;
    var height = document.documentElement.scrollHeight - document.documentElement.clientHeight;
    document.getElementById("prog").style.width = ((winScroll / height) * 100) + "%";
};
var scrolling = false, scInt;
function toggleScroll() {
    scrolling = !scrolling;
    var btn = document.getElementById("scBtn");
    if(scrolling) {
        btn.innerText = "⏸️ إيقاف";
        btn.style.background = "#ff0055"; btn.style.color = "#fff";
        scInt = setInterval(function(){ window.scrollBy(0, 2); }, 20);
    } else {
        btn.innerText = "⏬ تمرير تلقائي";
        btn.style.background = "#00ffcc"; btn.style.color = "#000";
        clearInterval(scInt);
    }
}
</script></body></html>"""

OFFLINE = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>مكتبتي</title>""" + CSS + """</head><body>
<div class="nav"><a href="/" class="btn">🔙 الرئيسية</a><span class="logo">📚 مكتبتي المحفوظة</span></div>
{% for s in saved %}<div class="row"><span>📖 {{ s }}</span><a href="/read_local/{{ s }}" class="act" style="background:#ff0055;color:#fff;">قراءة</a></div>{% endfor %}</body></html>"""

def get_imgs(ch_url):
    soup = BeautifulSoup(requests.get(ch_url, headers=HEADERS, timeout=15).text, "html.parser")
    imgs = []
    for img in soup.find_all("img"):
        src = img.get("data-src") or img.get("data-lazy-src") or img.get("src")
        if src:
            full = urljoin(ch_url, src.strip())
            if any(e in full.lower() for e in [".jpg", ".jpeg", ".png", ".webp"]) and "logo" not in full.lower() and full not in imgs:
                imgs.append(full)
    prev_a = soup.select_one(".prev_page")
    next_a = soup.select_one(".next_page")
    prev_u = quote(prev_a["href"]) if prev_a and prev_a.get("href") else ""
    next_u = quote(next_a["href"]) if next_a and next_a.get("href") else ""
    return imgs, prev_u, next_u

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    tab = request.args.get("tab", "alphabet")
    page = int(request.args.get("page", 1))
    titles_map = {"alphabet": "📚 جميع المانغا والمانهوا", "latest": "🔥 أحدث المانغا", "rating": "⭐ الأعلى تقييماً", "views": "👑 الأكثر شهرة", "new-manga": "🆕 المضافة حديثاً"}
    sec_title = f"🔍 نتائج البحث: {q}" if q else titles_map.get(tab, "📚 الكل")
    items = []
    for p in [page * 2 - 1, page * 2]:
        url = f"{SOURCE_URL}/page/{p}/?s={quote(q)}&post_type=wp-manga" if q else f"{SOURCE_URL}/manga/page/{p}/?m_orderby={tab}"
        try:
            soup = BeautifulSoup(requests.get(url, headers=HEADERS, timeout=12).text, "html.parser")
            for box in soup.select(".page-item-detail, .c-tabs-item__content"):
                a, img = box.select_one("a"), box.select_one("img")
                if a and img:
                    im_src = img.get("data-src") or img.get("src") or ""
                    items.append({"title": a.get("title") or a.text.strip(), "url": quote(a["href"]), "img": im_src, "img_q": quote(im_src)})
        except:
            continue
    return render_template_string(HOME, items=items, q=q, tab=tab, page=page, sec_title=sec_title, msg=request.args.get("msg"), user=session.get("user"))

@app.route("/register", methods=["GET", "POST"])
def register():
    err = None
    if request.method == "POST":
        u, p = request.form["username"].strip(), request.form["password"].strip()
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("INSERT INTO users (username, password, read_count) VALUES (?, ?, 0)", (u, p))
            conn.commit()
            conn.close()
            session["user"] = u
            return redirect(url_for("index", msg=f"🎉 أهلاً بك {u}!"))
        except:
            err = "⚠️ اسم المستخدم مستخدم مسبقاً."
    return render_template_string(AUTH, mode="إنشاء حساب جديد", is_login=False, err=err)

@app.route("/login", methods=["GET", "POST"])
def login():
    err = None
    if request.method == "POST":
        u, p = request.form["username"].strip(), request.form["password"].strip()
        conn = sqlite3.connect(DB_PATH)
        cur = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p)).fetchone()
        conn.close()
        if cur:
            session["user"] = u
            return redirect(url_for("index", msg=f"👋 مرحباً {u}!"))
        err = "❌ بيانات الدخول غير صحيحة."
    return render_template_string(AUTH, mode="تسجيل الدخول", is_login=True, err=err)

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("index"))

@app.route("/fav")
def fav():
    if "user" not in session:
        return redirect(url_for("login"))
    t, u, im = request.args.get("title"), request.args.get("url"), request.args.get("img", "")
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR REPLACE INTO favorites (username, manga_title, manga_url, manga_img) VALUES (?, ?, ?, ?)", (session["user"], t, quote(u), im))
    conn.commit()
    conn.close()
    return redirect(url_for("index", msg=f"❤️ تمت إضافة {t} للمفضلة!"))

@app.route("/profile")
def profile():
    if "user" not in session:
        return redirect(url_for("login"))
    conn = sqlite3.connect(DB_PATH)
    u_row = conn.execute("SELECT read_count FROM users WHERE username=?", (session["user"],)).fetchone()
    count = u_row[0] if u_row else 0
    records = conn.execute("SELECT manga_title, chapter_name, chapter_url FROM history WHERE username=?", (session["user"],)).fetchall()
    favs = conn.execute("SELECT manga_title, manga_url, manga_img, manga_img FROM favorites WHERE username=?", (session["user"],)).fetchall()
    conn.close()
    return render_template_string(PROFILE, user=session["user"], count=count, rank=get_rank(count), records=records, favs=favs)

@app.route("/details")
def details():
    url = request.args.get("url")
    m_img = request.args.get("img", "")
    soup = BeautifulSoup(requests.get(url, headers=HEADERS, timeout=15).text, "html.parser")
    h1 = soup.select_one("h1")
    title = h1.text.strip() if h1 else "Manga"
    chapters = [{"name": a.text.strip(), "url": quote(a["href"])} for a in soup.select(".wp-manga-chapter a")]
    return render_template_string(DETAILS, title=title, chapters=chapters, m_url=quote(url), m_img=m_img)

@app.route("/read_online")
def read_online():
    url, m_title, c_name = request.args.get("url"), request.args.get("m_title", "مانغا"), request.args.get("c_name", "فصل")
    m_url = request.args.get("m_url", "")
    if "user" in session:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("INSERT OR REPLACE INTO history (username, manga_title, chapter_name, chapter_url) VALUES (?, ?, ?, ?)", (session["user"], m_title, c_name, quote(url)))
        conn.execute("UPDATE users SET read_count = read_count + 1 WHERE username=?", (session["user"],))
        conn.commit()
        conn.close()
    imgs, prev_u, next_u = get_imgs(url)
    return render_template_string(READER, title=f"{m_title} - {c_name}", imgs=imgs, prev_u=prev_u, next_u=next_u, m_title=m_title, m_url=m_url)

@app.route("/save")
def save():
    url = request.args.get("url")
    name = request.args.get("name", "ch").replace("/", "_").replace(" ", "_")
    imgs, _, _ = get_imgs(url)
    ch_dir = os.path.join(LIBRARY_DIR, name)
    os.makedirs(ch_dir, exist_ok=True)
    for idx, i_url in enumerate(imgs, 1):
        try:
            with open(os.path.join(ch_dir, f"{idx:03d}.jpg"), "wb") as f:
                f.write(requests.get(i_url, headers=HEADERS, timeout=10).content)
        except:
            continue
    return redirect(url_for("index", msg=f"✅ تم حفظ {name} ({len(imgs)} صفحة)!"))

@app.route("/offline")
def offline():
    saved = sorted([d for d in os.listdir(LIBRARY_DIR) if os.path.isdir(os.path.join(LIBRARY_DIR, d))])
    return render_template_string(OFFLINE, saved=saved)

@app.route("/read_local/<title>")
def read_local(title):
    pages = [f"/img/{title}/{p}" for p in sorted(os.listdir(os.path.join(LIBRARY_DIR, title)))]
    return render_template_string(READER, title=title, imgs=pages, prev_u="", next_u="", m_title=title, m_url="")

@app.route("/img/<title>/<file>")
def img(title, file):
    return send_from_directory(os.path.join(LIBRARY_DIR, title), file)

if __name__ == "__main__":
    print("\n🚀 KuroScroll Pro RGB يعمل الآن بكامل الميزات على: http://127.0.0")
    app.run(host="127.0.0.1", port=5000)
