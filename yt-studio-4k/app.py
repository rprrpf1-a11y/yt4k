import os
from pathlib import Path
from urllib.parse import quote, urlparse

import requests as http_requests
from flask import Flask, Response, abort, jsonify, render_template, request, send_file, stream_with_context
from waitress import serve
from werkzeug.middleware.proxy_fix import ProxyFix

from services.tools_data import TOOL_CATEGORIES, build_tool_guide, get_all_tool_slugs, get_tool_by_slug
from services.yt_service import (
    COOKIES_FILE,
    DOWNLOADS_DIR,
    FFMPEG_PATH,
    _get_yt_proxies,
    build_audio_stream_spec,
    build_clip_stream_spec,
    build_video_stream_spec,
    clean_ytdlp_error,
    convert_local_media,
    download_and_convert_thumbnail,
    fetch_media_info,
    fetch_subtitles_content,
    iter_direct_stream,
    iter_ffmpeg_stream,
    job_manager,
    process_local_image,
)

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)


def _get_worker_url() -> str:
    return (os.environ.get("WORKER_URL") or "").strip().rstrip("/")


def _worker_headers() -> dict:
    secret = (os.environ.get("WORKER_SECRET") or "").strip()
    return {"X-Worker-Secret": secret} if secret else {}


@app.before_request
def _enforce_worker_secret():
    if os.environ.get("REQUIRE_WORKER_SECRET") == "1" and request.path.startswith("/api/"):
        expected = (os.environ.get("WORKER_SECRET") or "").strip()
        if expected and request.headers.get("X-Worker-Secret") != expected:
            return jsonify({"error": "Unauthorized worker request"}), 401


def _proxy_json_to_worker(path: str, method: str = "GET", json_body: dict = None) -> Response:
    target = f"{_get_worker_url()}{path}"
    try:
        resp = http_requests.request(
            method,
            target,
            params=request.args,
            json=json_body,
            headers=_worker_headers(),
            timeout=60,
        )
        return Response(
            resp.content,
            status=resp.status_code,
            mimetype=resp.headers.get("Content-Type", "application/json"),
        )
    except Exception as exc:
        return jsonify({"error": f"Worker connection failed: {exc}"}), 502


def _proxy_stream_to_worker(path: str) -> Response:
    target = f"{_get_worker_url()}{path}"
    try:
        upstream = http_requests.get(
            target,
            params=request.args,
            headers=_worker_headers(),
            stream=True,
            timeout=60,
        )
    except Exception as exc:
        return jsonify({"error": f"Worker stream failed: {exc}"}), 502

    if upstream.status_code >= 400:
        body = upstream.content
        ctype = upstream.headers.get("Content-Type", "application/json")
        upstream.close()
        return Response(body, status=upstream.status_code, mimetype=ctype)

    resp_headers = {
        "Cache-Control": "no-store",
        "X-Accel-Buffering": "no",
    }
    for key in ("Content-Disposition", "Content-Length"):
        if upstream.headers.get(key):
            resp_headers[key] = upstream.headers[key]

    def generate():
        try:
            for chunk in upstream.iter_content(chunk_size=65536):
                if chunk:
                    yield chunk
        finally:
            upstream.close()

    return Response(
        stream_with_context(generate()),
        status=upstream.status_code,
        mimetype=upstream.headers.get("Content-Type", "application/octet-stream"),
        headers=resp_headers,
    )


def _is_valid_youtube_url(url: str) -> bool:
    if not url or not isinstance(url, str):
        return False
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        return False
    host = parsed.netloc.lower()
    allowed = (
        "youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be",
        "instagram.com", "www.instagram.com",
        "facebook.com", "www.facebook.com", "m.facebook.com", "fb.watch",
        "linkedin.com", "www.linkedin.com",
        "twitter.com", "www.twitter.com", "x.com", "www.x.com",
    )
    return any(host == d or host.endswith("." + d) for d in allowed)


@app.route("/")
def index():
    return render_template(
        "index.html",
        ffmpeg_available=bool(FFMPEG_PATH),
        cookies_configured=COOKIES_FILE.is_file(),
    )


@app.route("/api/health", methods=["GET"])
def health():
    proxies = _get_yt_proxies()
    return jsonify({
        "ok": True,
        "ffmpeg": bool(FFMPEG_PATH),
        "ffmpeg_path": FFMPEG_PATH,
        "cookies_configured": COOKIES_FILE.is_file(),
        "worker_configured": bool(_get_worker_url()),
        "proxy_configured": bool(proxies),
        "proxy_count": len(proxies),
    })


@app.route("/api/cookies", methods=["GET", "POST", "DELETE"])
def api_cookies():
    if request.method == "GET":
        return jsonify({"configured": COOKIES_FILE.is_file()})
    if request.method == "DELETE":
        COOKIES_FILE.unlink(missing_ok=True)
        return jsonify({"configured": False})

    raw_text = ""
    if "file" in request.files:
        raw_text = request.files["file"].read().decode("utf-8", errors="replace")
    else:
        data = request.get_json(silent=True) or {}
        raw_text = data.get("content") or ""

    if not raw_text.strip() or ("youtube.com" not in raw_text and "google.com" not in raw_text and "# Netscape" not in raw_text):
        return jsonify({"error": "Invalid cookies.txt file. Export Netscape-format cookies from your signed-in YouTube browser tab."}), 400

    COOKIES_FILE.write_text(raw_text, encoding="utf-8")
    return jsonify({"configured": True})


@app.route("/api/contact", methods=["POST"])
def api_contact():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    subject = (data.get("subject") or "").strip()
    message = (data.get("message") or "").strip()

    if not name or not email or not message or "@" not in email:
        return jsonify({"error": "Please provide your name, a valid email address, and a message."}), 400

    messages_dir = Path(__file__).resolve().parent / "messages"
    messages_dir.mkdir(exist_ok=True)
    import json, time, uuid
    record = {
        "id": uuid.uuid4().hex[:10],
        "timestamp": time.time(),
        "name": name,
        "email": email,
        "subject": subject or "General Inquiry",
        "message": message,
    }
    (messages_dir / f"{int(record['timestamp'])}_{record['id']}.json").write_text(
        json.dumps(record, indent=2), encoding="utf-8"
    )
    return jsonify({"ok": True, "message": "Thank you! Your message has been received."})


@app.route("/api/convert", methods=["POST"])
def api_convert():
    if "file" not in request.files:
        return jsonify({"error": "Please select a video or audio file to convert."}), 400

    up = request.files["file"]
    if not up.filename:
        return jsonify({"error": "Empty filename."}), 400

    import shutil, uuid
    work_dir = DOWNLOADS_DIR / f"conv_{uuid.uuid4().hex[:8]}"
    work_dir.mkdir(parents=True, exist_ok=True)
    in_path = work_dir / Path(up.filename).name
    up.save(in_path)

    try:
        out_path, out_name, mime = convert_local_media(
            input_path=in_path,
            orig_name=up.filename,
            action=request.form.get("action", "convert"),
            target_format=request.form.get("format", "mp3"),
            bitrate=request.form.get("bitrate", "320"),
            scale_height=request.form.get("height", "720"),
            start_time=request.form.get("start_time", ""),
            end_time=request.form.get("end_time", ""),
        )
        data = out_path.read_bytes()
        return Response(
            data,
            mimetype=mime,
            headers={
                "Content-Disposition": _content_disposition(out_name),
                "Cache-Control": "no-store",
            },
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 422
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


@app.route("/api/image", methods=["POST"])
def api_image():
    if "file" not in request.files:
        return jsonify({"error": "Please select an image file."}), 400
    up = request.files["file"]
    if not up.filename:
        return jsonify({"error": "Empty filename."}), 400

    try:
        out_bytes, out_name, mime = process_local_image(
            raw_bytes=up.read(),
            orig_name=up.filename,
            action=request.form.get("action", "convert"),
            target_format=request.form.get("format", "webp"),
            quality=int(request.form.get("quality") or 85),
            width=int(request.form.get("width") or 1280),
            ratio=request.form.get("ratio", "16:9"),
            transform=request.form.get("transform", "rotate90"),
            effect=request.form.get("effect", "grayscale"),
        )
        return Response(
            out_bytes,
            mimetype=mime,
            headers={
                "Content-Disposition": _content_disposition(out_name),
                "Cache-Control": "no-store",
            },
        )
    except Exception as exc:
        return jsonify({"error": str(exc)}), 422


@app.route("/api/info", methods=["POST"])
def api_info():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    force_playlist = bool(data.get("force_playlist", False))
    cookies_browser = (data.get("cookies_browser") or "").strip() or None
    cookies_file = (data.get("cookies_file") or "").strip() or None

    if not _is_valid_youtube_url(url):
        return jsonify({"error": "Please enter a valid YouTube, Instagram, Facebook, LinkedIn, or X (Twitter) URL."}), 400

    if _get_worker_url():
        return _proxy_json_to_worker("/api/info", method="POST", json_body=data)

    try:
        info = fetch_media_info(
            url,
            force_playlist=force_playlist,
            cookies_browser=cookies_browser,
            cookies_file=cookies_file,
        )
        return jsonify(info)
    except Exception as exc:
        return jsonify({"error": clean_ytdlp_error(str(exc)), "auth_required": "sign in to confirm" in str(exc).lower()}), 422


def _content_disposition(filename: str) -> str:
    ascii_name = filename.encode("ascii", "ignore").decode("ascii").strip() or "download"
    ascii_name = ascii_name.replace('"', "")
    utf8_name = quote(filename, safe="")
    return f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{utf8_name}'


def _make_stream_response(spec: dict) -> Response:
    stream_proxy = spec.get("proxy")
    if spec["mode"] == "direct":
        gen = iter_direct_stream(spec["url"], headers=spec.get("headers"), proxy=stream_proxy)
    else:
        gen = iter_ffmpeg_stream(spec["cmd"], proxy=stream_proxy)

    headers = {
        "Content-Disposition": _content_disposition(spec["filename"]),
        "Cache-Control": "no-store",
        "X-Accel-Buffering": "no",
    }
    if spec.get("filesize"):
        headers["Content-Length"] = str(int(spec["filesize"]))

    return Response(
        stream_with_context(gen),
        mimetype=spec["mime"],
        headers=headers,
    )


@app.route("/api/stream/video", methods=["GET"])
def api_stream_video():
    url = (request.args.get("url") or "").strip()
    if not _is_valid_youtube_url(url):
        return jsonify({"error": "Invalid YouTube URL."}), 400
    if _get_worker_url():
        return _proxy_stream_to_worker("/api/stream/video")
    try:
        spec = build_video_stream_spec(
            url=url,
            video_id=(request.args.get("id") or "").strip() or None,
            height=int(request.args.get("height") or 2160),
            container=(request.args.get("container") or "mp4").strip(),
            codec_pref=(request.args.get("codec_pref") or "auto").strip(),
            format_id=(request.args.get("format_id") or "").strip() or None,
        )
        return _make_stream_response(spec)
    except Exception as exc:
        return jsonify({"error": clean_ytdlp_error(str(exc))}), 422


@app.route("/api/stream/audio", methods=["GET"])
def api_stream_audio():
    url = (request.args.get("url") or "").strip()
    if not _is_valid_youtube_url(url):
        return jsonify({"error": "Invalid YouTube URL."}), 400
    if _get_worker_url():
        return _proxy_stream_to_worker("/api/stream/audio")
    try:
        spec = build_audio_stream_spec(
            url=url,
            video_id=(request.args.get("id") or "").strip() or None,
            audio_format=(request.args.get("audio_format") or "mp3").strip(),
            bitrate=(request.args.get("bitrate") or "320").strip(),
        )
        return _make_stream_response(spec)
    except Exception as exc:
        return jsonify({"error": clean_ytdlp_error(str(exc))}), 422


@app.route("/api/stream/clip", methods=["GET"])
def api_stream_clip():
    url = (request.args.get("url") or "").strip()
    if not _is_valid_youtube_url(url):
        return jsonify({"error": "Invalid YouTube URL."}), 400
    if _get_worker_url():
        return _proxy_stream_to_worker("/api/stream/clip")
    try:
        spec = build_clip_stream_spec(
            url=url,
            video_id=(request.args.get("id") or "").strip() or None,
            start_time=(request.args.get("start_time") or "0").strip(),
            end_time=(request.args.get("end_time") or "15").strip(),
            height=int(request.args.get("height") or 1080),
            container=(request.args.get("container") or "mp4").strip(),
        )
        return _make_stream_response(spec)
    except Exception as exc:
        return jsonify({"error": clean_ytdlp_error(str(exc))}), 422


@app.route("/api/download", methods=["POST"])
def api_download():
    data = request.get_json(silent=True) or {}
    tool = (data.get("tool") or "video").lower()
    if tool not in ("video", "audio", "clip", "gif", "playlist"):
        return jsonify({"error": f"Unknown tool: {tool}"}), 400

    if tool != "playlist":
        url = (data.get("url") or "").strip()
        if not _is_valid_youtube_url(url):
            return jsonify({"error": "Invalid YouTube URL."}), 400

    if _get_worker_url():
        return _proxy_json_to_worker("/api/download", method="POST", json_body=data)

    job = job_manager.create_job(tool, data)
    return jsonify(job), 202


@app.route("/api/jobs", methods=["GET"])
def api_jobs():
    if _get_worker_url():
        return _proxy_json_to_worker("/api/jobs", method="GET")
    return jsonify({"jobs": job_manager.list_jobs()})


@app.route("/api/jobs/<job_id>", methods=["GET"])
def api_job_status(job_id: str):
    if _get_worker_url():
        return _proxy_json_to_worker(f"/api/jobs/{job_id}", method="GET")
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)


@app.route("/api/file/<job_id>", methods=["GET"])
def api_download_file(job_id: str):
    if _get_worker_url():
        return _proxy_stream_to_worker(f"/api/file/{job_id}")
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    if job.get("status") != "completed" or not job.get("filepath"):
        return jsonify({"error": "File is not ready yet"}), 409

    fpath = Path(job["filepath"])
    if not fpath.is_file():
        return jsonify({"error": "File no longer exists on server"}), 404

    return send_file(
        fpath,
        as_attachment=True,
        download_name=job.get("filename") or fpath.name,
    )


@app.route("/api/subtitles", methods=["POST"])
def api_subtitles():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    lang = (data.get("lang") or "en").strip()
    fmt = (data.get("format") or "txt").strip().lower()
    download_flag = bool(data.get("download", False))
    cookies_browser = (data.get("cookies_browser") or "").strip() or None
    cookies_file = (data.get("cookies_file") or "").strip() or None

    if not _is_valid_youtube_url(url):
        return jsonify({"error": "Invalid YouTube URL."}), 400

    if _get_worker_url():
        return _proxy_json_to_worker("/api/subtitles", method="POST", json_body=data)

    try:
        res = fetch_subtitles_content(
            url,
            lang=lang,
            fmt=fmt,
            cookies_browser=cookies_browser,
            cookies_file=cookies_file,
        )
        if download_flag:
            return Response(
                res["content"],
                mimetype="text/plain; charset=utf-8",
                headers={
                    "Content-Disposition": f'attachment; filename="{res["filename"]}"',
                },
            )
        return jsonify(res)
    except Exception as exc:
        return jsonify({"error": clean_ytdlp_error(str(exc)), "auth_required": "sign in to confirm" in str(exc).lower()}), 422


@app.route("/api/thumbnail", methods=["GET"])
def api_thumbnail():
    thumb_url = (request.args.get("url") or "").strip()
    title = (request.args.get("title") or "thumbnail").strip()
    fmt = (request.args.get("format") or "jpg").strip().lower()

    parsed = urlparse(thumb_url)
    if parsed.scheme not in ("http", "https") or (
        "ytimg.com" not in parsed.netloc.lower() and "ggpht.com" not in parsed.netloc.lower()
    ):
        return jsonify({"error": "Invalid thumbnail URL."}), 400

    try:
        content, filename, mime = download_and_convert_thumbnail(thumb_url, title, fmt)
        return Response(
            content,
            mimetype=mime,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except Exception as exc:
        return jsonify({"error": clean_ytdlp_error(str(exc)), "auth_required": "sign in to confirm" in str(exc).lower()}), 422


@app.route("/tools/<slug>")
def tool_page(slug: str):
    tool = get_tool_by_slug(slug)
    if not tool:
        abort(404)
    guide = build_tool_guide(tool)
    related = [t for t in tool["category"]["tools"] if t["slug"] != slug][:6]
    return render_template(
        "tool_page.html",
        tool=tool,
        guide=guide,
        related=related,
        ffmpeg_available=bool(FFMPEG_PATH),
    )


@app.route("/privacy-policy")
def privacy_page():
    return render_template("info_page.html", page_kind="privacy", ffmpeg_available=bool(FFMPEG_PATH))


@app.route("/about")
def about_page():
    return render_template(
        "info_page.html",
        page_kind="about",
        categories=TOOL_CATEGORIES,
        ffmpeg_available=bool(FFMPEG_PATH),
    )


@app.route("/ads.txt")
def ads_txt():
    # Replace pub-0000000000000000 with your Google AdSense Publisher ID when approved
    body = "# google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0\n"
    return Response(body, mimetype="text/plain")


@app.route("/robots.txt")
def robots_txt():
    base = request.url_root.rstrip("/")
    body = f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n"
    return Response(body, mimetype="text/plain")


@app.route("/googlecccccdc404ce1a05.html")
def google_site_verification():
    return Response("google-site-verification: googlecccccdc404ce1a05.html", mimetype="text/html")


@app.route("/sitemap.xml")
def sitemap_xml():
    from datetime import date
    today = date.today().isoformat()
    base = request.url_root.rstrip("/")
    entries = [
        (f"{base}/", "daily", "1.0"),
        (f"{base}/about", "monthly", "0.5"),
        (f"{base}/privacy-policy", "monthly", "0.5"),
    ] + [(f"{base}/tools/{slug}", "weekly", "0.8") for slug in get_all_tool_slugs()]
    items = "\n".join(
        f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>{freq}</changefreq>\n    <priority>{prio}</priority>\n  </url>"
        for loc, freq, prio in entries
    )
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{items}\n</urlset>\n'
    return Response(xml, mimetype="application/xml")


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5050"))
    print(f"YT4K Studio running on http://{host}:{port} (FFmpeg: {'OK' if FFMPEG_PATH else 'MISSING'})")
    serve(
        app,
        host=host,
        port=port,
        threads=8,
        trusted_proxy="*",
        trusted_proxy_headers={"x-forwarded-for", "x-forwarded-proto", "x-forwarded-host"},
    )
