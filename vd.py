
from flask import Flask, jsonify, render_template_string
import os

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Movie Player</title>

<script src="https://cdn.jsdelivr.net/npm/hls.js@latest"></script>

<style>
body {
    margin: 0;
    background: #101010;
    color: white;
    font-family: Arial, sans-serif;
    text-align: center;
}
.container {
    max-width: 900px;
    margin: 35px auto;
    padding: 15px;
}
h2 { color: #00d084; }
input {
    width: 75%;
    padding: 13px;
    border: 0;
    border-radius: 5px;
    margin: 8px 0;
}
button {
    padding: 12px 20px;
    background: #00a86b;
    color: white;
    border: 0;
    border-radius: 5px;
    cursor: pointer;
}
video {
    width: 100%;
    max-height: 75vh;
    background: black;
    margin-top: 20px;
}
#status {
    color: #ddd;
    margin: 15px;
}
</style>
</head>

<body>
<div class="container">
    <h2>Movie Player</h2>

    <p>Apni authorized MP4 ya HLS video URL enter karein.</p>

    <input id="videoUrl"
           type="url"
           placeholder="https://your-domain.com/video.m3u8">

    <button onclick="playVideo()">Play Video</button>

    <video id="video" controls playsinline></video>

    <p id="status">Ready</p>
</div>

<script>
let hls = null;

function playVideo() {
    const input = document.getElementById("videoUrl");
    const video = document.getElementById("video");
    const status = document.getElementById("status");

    const url = input.value.trim();

    let parsed;
    try {
        parsed = new URL(url);
    } catch (e) {
        status.textContent = "Invalid video URL";
        return;
    }

    if (!["http:", "https:"].includes(parsed.protocol)) {
        status.textContent = "Only HTTP/HTTPS URLs allowed";
        return;
    }

    if (hls) {
        hls.destroy();
        hls = null;
    }

    video.pause();
    video.removeAttribute("src");
    video.load();

    if (url.toLowerCase().split("?")[0].endsWith(".m3u8")) {

        if (Hls.isSupported()) {
            hls = new Hls();

            hls.loadSource(url);
            hls.attachMedia(video);

            hls.on(Hls.Events.MANIFEST_PARSED, function() {
                status.textContent = "Video ready";
                video.play().catch(() => {
                    status.textContent = "Press Play to start";
                });
            });

            hls.on(Hls.Events.ERROR, function(event, data) {
                if (data.fatal) {
                    status.textContent =
                        "HLS playback error: " + data.type;
                }
            });

        } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
            video.src = url;
            video.play().catch(() => {
                status.textContent = "Press Play to start";
            });
        } else {
            status.textContent = "HLS is not supported";
        }

    } else {
        video.src = url;
        video.play().catch(() => {
            status.textContent = "Press Play to start";
        });
    }
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/movie/<movie_id>")
def movie(movie_id):
    return render_template_string(HTML)

@app.route("/health")
def health():
    return jsonify({
        "ok": True,
        "status": "running"
    })

@app.route("/favicon.ico")
def favicon():
    return "", 204

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Server running on port {port}")
    app.run(
        host="0.0.0.0",
        port=port,
        debug=False,
        threaded=True
    )
