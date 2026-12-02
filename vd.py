import os
import re
from urllib.parse import urlparse

from flask import Flask, jsonify, request
from playwright.sync_api import sync_playwright, TimeoutError

app = Flask(__name__)

PORT = int(os.environ.get("PORT", 5000))

ALLOWED_HOSTS = {
    host.strip().lower()
    for host in os.environ.get("ALLOWED_HOSTS", "").split(",")
    if host.strip()
}


def validate_url(url):
    if not url:
        raise ValueError("URL missing")

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS allowed")

    if not parsed.hostname:
        raise ValueError("Invalid hostname")

    if parsed.hostname.lower() not in ALLOWED_HOSTS:
        raise ValueError("Website is not in ALLOWED_HOSTS")

    return url


def inspect_page(url):
    result = {
        "url": url,
        "title": None,
        "status": None,
        "final_url": None,
        "text": None,
        "error": None
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        try:
            page = browser.new_page(
                viewport={
                    "width": 1365,
                    "height": 900
                },
                locale="en-US"
            )

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=45000
            )

            page.wait_for_timeout(1000)

            result["title"] = page.title()
            result["final_url"] = page.url
            result["status"] = (
                response.status if response else None
            )

            text = page.locator("body").inner_text(
                timeout=10000
            )

            result["text"] = re.sub(
                r"\s+", " ", text
            ).strip()[:1000]

        except TimeoutError:
            result["error"] = "Page loading timeout"

        except Exception as e:
            result["error"] = str(e)

        finally:
            browser.close()

    return result


@app.route("/")
def home():
    return """
    <h2>Authorized Website Inspector</h2>

    <form action="/inspect" method="get">
        <input
            name="url"
            placeholder="https://your-website.com"
            style="width:300px;padding:10px"
        >
        <button type="submit">Inspect</button>
    </form>
    """


@app.route("/health")
def health():
    return jsonify({
        "ok": True,
        "status": "running"
    })


@app.route("/inspect")
def inspect():
    try:
        url = validate_url(
            request.args.get("url", "")
        )

        result = inspect_page(url)

        return jsonify({
            "ok": True,
            "result": result
        })

    except ValueError as e:
        return jsonify({
            "ok": False,
            "error": str(e)
        }), 400

    except Exception as e:
        app.logger.exception("Inspection failed")

        return jsonify({
            "ok": False,
            "error": str(e)
        }), 500


if __name__ == "__main__":
    print(
        f"Server running on port {PORT}"
    )

    app.run(
        host="0.0.0.0",
        port=PORT,
        debug=False,
        use_reloader=False,
        threaded=True
    )
