# vd.py - VidFast Auto Player (GITHUB ACTIONS FIX - v4)
# Run local: py vd.py
# Open: http://127.0.0.1:5000/movie/1265609

from flask import Flask, jsonify, request, Response
from playwright.sync_api import sync_playwright
import time, requests, re, os
from urllib.parse import quote, urljoin, urlparse

app = Flask(__name__)

BLOCK = ["swingle", "vinnyvower", "7nmvn73b484n9e6", "googletagmanager", "google-analytics", "g/collect", "umami"]
CACHE = {}

UP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://vidfast.vc/",
    "Origin": "https://vidfast.vc",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
}

def get_m3u8(movie_id, media_type="movie"):
    if movie_id in CACHE and time.time() - CACHE[movie_id]["time"] < 240:
        print(f"[CACHE] {movie_id}")
        return CACHE[movie_id]["url"]
    url = f"https://vidfast.vc/movie/{movie_id}" if media_type == "movie" else f"https://vidfast.vc/tv/{movie_id}"
    print(f"[SCRAPE] {url}")
    found = {"url": None, "all": []}
    def on_request(req):
        u = req.url
        if ".m3u8" in u:
            print(f"[M3U8 SEEN] {u[:150]}")
            found["all"].append(u)
            if "master.m3u8" in u and not found["url"]:
                found["url"] = u
                print(f"[FOUND MASTER] {u}")
    def on_response(resp):
        try:
            u = resp.url
            if ".m3u8" in u and u not in found["all"]:
                print(f"[M3U8 RESP] {u[:150]}")
                found["all"].append(u)
                if "master.m3u8" in u and not found["url"]:
                    found["url"] = u
        except:
            pass
    with sync_playwright() as p:
browser = p.chromium.launch(headless=True, args=[
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-blink-features=AutomationControlled",
    "--window-size=1920,1080",
    "--disable-features=IsolateOrigins,site-per-process"
])        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", viewport={"width": 1920, "height": 1080}, locale="en-US", timezone_id="Asia/Karachi")
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        def route_handler(route):
            u = route.request.url
            if any(b in u for b in BLOCK):
                route.abort()
            else:
                route.continue_()
        context.route("**/*", route_handler)
        page = context.new_page()
        page.on("request", on_request)
        page.on("response", on_response)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)
            print(f"[PAGE TITLE] {page.title()}")
            try:
                html = page.content()
                m = re.findall(r'https?://[^\s"\'\\]+\.m3u8[^\s"\'\\]*', html)
                print(f"[HTML M3U8] {m[:3]}")
                if m and not found["url"]:
                    found["url"] = m[0]
                    found["all"].append(m[0])
            except Exception as e:
                print(f"[HTML ERR] {e}")
            print("[CLICK] Play dhoond raha hun...")
            for attempt in range(5):
                if found["url"]:
                    break
                try:
                    page.evaluate("() => { const b = document.querySelector('button'); if(b) b.click(); const v = document.querySelector('video'); if(v) v.play(); document.body.click(); }")
                    print(f"[CLICK TRY {attempt+1}] JS click kiya")
                except Exception as e:
                    print(f"[CLICK ERR] {e}")
                try:
                    page.mouse.click(960, 540)
                except:
                    pass
                for i in range(20):
                    if found["url"]:
                        break
                    page.wait_for_timeout(500)
            try:
                for frame in page.frames:
                    try:
                        fhtml = frame.content()
                        m2 = re.findall(r'https?://[^\s"\'\\]+\.m3u8[^\s"\'\\]*', fhtml)
                        if m2:
                            print(f"[IFRAME M3U8] {m2[:2]}")
                            if not found["url"]:
                                found["url"] = m2[0]
                    except:
                        pass
            except Exception as e:
                print(f"[FRAME ERR] {e}")
        except Exception as e:
            print(f"[WARN] {e}")
        print(f"[DONE] Total m3u8: {len(found['all'])}")
        try:
            browser.close()
        except:
            pass
    if found["url"]:
        CACHE[movie_id] = {"url": found["url"], "time": time.time()}
        return found["url"]
    if found["all"]:
        CACHE[movie_id] = {"url": found["all"][0], "time": time.time()}
        return found["all"][0]
    return None

def rewrite_m3u8(text, base_url):
    parsed = urlparse(base_url)
    token_qs = parsed.query
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            out.append("")
            continue
        if line.startswith("#") and 'URI="' in line:
            def repl(m):
                uri = m.group(1)
                full = uri if uri.startswith("http") else urljoin(base_url, uri)
                if token_qs and "s=" not in full:
                    full = full + ("&" if "?" in full else "?") + token_qs
                return f'URI="/proxy/seg?url={quote(full, safe="")}"'
            line = re.sub(r'URI="([^"]+)"', repl, line)
            out.append(line)
            continue
        if line.startswith("#"):
            out.append(line)
            continue
        full = line if line.startswith("http") else urljoin(base_url, line)
        if token_qs and "s=" not in full:
            full = full + ("&" if "?" in full else "?") + token_qs
        out.append(f"/proxy/seg?url={quote(full, safe='')}")
    return "\n".join(out)

@app.route("/proxy/m3u8")
def proxy_m3u8():
    mid = request.args.get("mid", "")
    real = get_m3u8(mid, "movie")
    if not real:
        return "m3u8 not found", 404
    print(f"[PROXY M3U8] {real[:100]}")
    r = requests.get(real, headers=UP_HEADERS, timeout=20)
    print(f"[PROXY M3U8 STATUS] {r.status_code} len={len(r.text)}")
    if r.status_code != 200:
        return f"goldenkite ne {r.status_code} diya: {r.text[:200]}", r.status_code
    fixed = rewrite_m3u8(r.text, real)
    return Response(fixed, content_type="application/vnd.apple.mpegurl")

@app.route("/proxy/seg")
def proxy_seg():
    url = request.args.get("url", "")
    if not url:
        return "no url", 400
    headers = dict(UP_HEADERS)
    if request.headers.get("Range"):
        headers["Range"] = request.headers.get("Range")
    try:
        r = requests.get(url, headers=headers, timeout=30, stream=True)
        print(f"[PROXY SEG] {r.status_code} {url[:110]}")
        ctype = r.headers.get("Content-Type", "")
        if ".m3u8" in url or "mpegurl" in ctype:
            text = r.text
            fixed = rewrite_m3u8(text, url)
            return Response(fixed, content_type="application/vnd.apple.mpegurl")
        resp_headers = {}
        for k in ["Content-Type", "Content-Length", "Accept-Ranges", "Content-Range"]:
            if k in r.headers:
                resp_headers[k] = r.headers[k]
        resp_headers["Access-Control-Allow-Origin"] = "*"
        return Response(r.iter_content(chunk_size=8192), status=r.status_code, headers=resp_headers, content_type=r.headers.get("Content-Type", "video/mp4"))
    except Exception as e:
        print(f"[PROXY ERR] {e}")
        return str(e), 502

PLAYER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#000000">
<title>VidFast Player - {MID}</title>
<script type="module" src="https://cdn.jsdelivr.net/npm/@videojs/cdn@10.7.0/video.js"></script>
<script type="module" src="https://cdn.jsdelivr.net/npm/@videojs/cdn@10.7.0/media/hlsjs-video.js"></script>
<style>
*{box-sizing:border-box}
html,body{width:100%;height:100%;margin:0;padding:0;overflow:hidden;background:#000}
body{font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}
#playerWrap{position:fixed;inset:0;width:100vw;height:100vh;height:100dvh;background:#000;overflow:hidden}
video-player,video-skin,hlsjs-video{display:block;width:100%;height:100%}
video-skin{height:100%;--media-controls-before-start:visible;--media-object-fit:cover;--media-object-position:center}
</style>
</head>
<body>
<div id="playerWrap">
  <video-player id="videoPlayer">
    <video-skin>
      <hlsjs-video id="media" playsinline preload="metadata"></hlsjs-video>
    </video-skin>
  </video-player>
</div>
<script type="module">
const MID = "{MID}";
const proxyUrl = "/proxy/m3u8?mid=" + encodeURIComponent(MID);
const media = document.getElementById("media");
const player = document.getElementById("videoPlayer");
media.source = {
  src: proxyUrl,
  engine: { hlsJs: { maxBufferLength: 30, maxMaxBufferLength: 60, enableWorker: true } }
};
media.addEventListener("error", event => { console.error("[PLAYER MEDIA ERROR]", event); });
player.addEventListener("error", event => { console.error("[VIDEO.JS PLAYER ERROR]", event); });
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return """<h2 style="font-family:system-ui">VidFast Player</h2>
    <p>URL me ID likho: <b>/movie/1265609</b> ya <b>/movie/550</b></p>
    <form onsubmit="location.href='/movie/'+document.getElementById('i').value;return false">
    <input id="i" placeholder="1265609" style="padding:8px"><button style="padding:8px">Play</button></form>"""

@app.route("/movie/<mid>")
def movie(mid):
    return PLAYER_HTML.replace("{MID}", mid)

@app.route("/api/m3u8/<mid>")
def api_m3u8(mid):
    url = get_m3u8(mid, "movie")
    if not url:
        return jsonify({"ok": False, "error": "m3u8 not found"}), 404
    return jsonify({"ok": True, "url": url})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Open: http://127.0.0.1:{port}/movie/1265609")
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False, threaded=True)
