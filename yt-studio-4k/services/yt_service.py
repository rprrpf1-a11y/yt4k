import glob
import io
import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

import requests
import yt_dlp
from PIL import Image, ImageFilter, ImageOps
from yt_dlp.utils import download_range_func


BASE_DIR = Path(__file__).resolve().parent.parent
DOWNLOADS_DIR = BASE_DIR / "downloads"
DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
COOKIES_FILE = BASE_DIR / "cookies.txt"

_INFO_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_CACHE_LOCK = threading.Lock()
_PROXY_LOCK = threading.Lock()
_PROXY_CURSOR = 0


def _get_yt_proxies() -> List[str]:
    """Parse one or more proxy URLs from YT_PROXY / YT_PROXIES (comma, newline, or space separated)."""
    combined = "\n".join(
        val for val in (os.environ.get("YT_PROXY"), os.environ.get("YT_PROXIES")) if val
    )
    seen = set()
    proxies: List[str] = []
    for item in re.split(r"[\s,;]+", combined.strip()):
        p = item.strip()
        if p and p not in seen:
            seen.add(p)
            proxies.append(p)
    return proxies


def _get_yt_proxy() -> str:
    proxies = _get_yt_proxies()
    return proxies[0] if proxies else ""


def _next_proxy_order() -> List[Optional[str]]:
    """Return proxies in round-robin starting order for load-balancing + automatic failover."""
    global _PROXY_CURSOR
    proxies = _get_yt_proxies()
    if not proxies:
        return [None]
    with _PROXY_LOCK:
        start = _PROXY_CURSOR % len(proxies)
        _PROXY_CURSOR += 1
    return proxies[start:] + proxies[:start]


def _is_proxy_retryable_error(exc: Exception) -> bool:
    lc = str(exc).lower()
    markers = (
        "failed to extract any player response",
        "sign in to confirm",
        "429",
        "too many requests",
        "403",
        "proxy",
        "tunnel",
        "timed out",
        "timeout",
        "connection",
        "reset",
        "eof",
    )
    return any(m in lc for m in markers)


def _extract_with_proxy_failover(
    url: str,
    base_opts: Dict[str, Any],
    download: bool = False,
) -> Tuple[Dict[str, Any], Optional[str]]:
    """Run yt-dlp extract_info rotating across YT_PROXY pool with failover."""
    candidates = _next_proxy_order()
    last_exc: Optional[Exception] = None
    for idx, proxy in enumerate(candidates):
        opts = dict(base_opts)
        if proxy:
            opts["proxy"] = proxy
        else:
            opts.pop("proxy", None)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=download)
            if isinstance(info, dict) and proxy:
                info["_yt_proxy"] = proxy
            return info, proxy
        except Exception as exc:
            last_exc = exc
            has_more = idx < len(candidates) - 1
            if has_more and _is_proxy_retryable_error(exc):
                continue
            raise
    if last_exc:
        raise last_exc
    raise RuntimeError("Failed to extract media info.")


def _cache_video_info(video_id: str, info: Dict[str, Any]) -> None:
    now = time.time()
    with _CACHE_LOCK:
        expired = [k for k, (ts, _) in _INFO_CACHE.items() if now - ts > 3600]
        for k in expired:
            _INFO_CACHE.pop(k, None)
        _INFO_CACHE[video_id] = (now, info)


def get_video_info_cached(url: str, video_id: Optional[str] = None) -> Dict[str, Any]:
    """Return cached yt-dlp info dict when available to avoid re-extraction delay."""
    vid = video_id or extract_video_id(url)
    if vid:
        with _CACHE_LOCK:
            entry = _INFO_CACHE.get(vid)
            if entry and (time.time() - entry[0] < 3600):
                return entry[1]
    opts = _base_ydl_opts()
    opts["noplaylist"] = True
    info, _ = _extract_with_proxy_failover(url, opts, download=False)
    if info.get("id"):
        _cache_video_info(info["id"], info)
    return info


def clean_ytdlp_error(msg: str) -> str:
    """Strip noisy yt-dlp prefixes and GitHub issue/wiki URLs for cleaner UI display."""
    text = re.sub(r"^ERROR:\s*(\[[^\]]+\]\s*[A-Za-z0-9_-]+:\s*)?", "", str(msg or "").strip())
    text = re.sub(r";?\s*please report this issue on\s+https://github\.com/\S+.*$", ".", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*See\s+https://github\.com/\S+\s+for\s+.*?(?:\.|$)", ".", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*Also see\s+https://github\.com/\S+.*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    lc = text.lower()
    if "sign in to confirm" in lc:
        return "YouTube is requesting sign-in verification for this video right now. Please try another public link or try again later."
    if "failed to extract any player response" in lc:
        return "YouTube blocked the media request from this cloud server IP or the video is unavailable."
    return text or "Unable to process this media link."


def find_ffmpeg() -> Optional[str]:
    """Locate ffmpeg executable on PATH or common Windows install locations."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    winget_glob = os.path.expandvars(
        r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\ffmpeg*\bin\ffmpeg.exe"
    )
    matches = glob.glob(winget_glob)
    if matches:
        return matches[0]
    return None


FFMPEG_PATH = find_ffmpeg()
FFMPEG_DIR = str(Path(FFMPEG_PATH).parent) if FFMPEG_PATH else None


def sanitize_filename(name: str, max_len: int = 120) -> str:
    """Make a string safe for Windows/POSIX filenames."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name or "youtube_media")
    cleaned = re.sub(r"\s+", " ", cleaned).strip().rstrip(". ")
    if not cleaned:
        cleaned = "youtube_media"
    return cleaned[:max_len]


def parse_timestamp(val: Any) -> float:
    """Convert HH:MM:SS, MM:SS, or numeric string into seconds."""
    if isinstance(val, (int, float)):
        return max(0.0, float(val))
    s = str(val or "0").strip()
    if not s:
        return 0.0
    if ":" not in s:
        try:
            return max(0.0, float(s))
        except ValueError:
            return 0.0
    parts = s.split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return 0.0
    if len(nums) == 2:
        return max(0.0, nums[0] * 60 + nums[1])
    if len(nums) == 3:
        return max(0.0, nums[0] * 3600 + nums[1] * 60 + nums[2])
    return 0.0


def format_duration(seconds: Optional[float]) -> str:
    if not seconds:
        return "0:00"
    total = int(round(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def format_bytes(size: Optional[float]) -> str:
    if not size or size <= 0:
        return "Est. N/A"
    units = ["B", "KB", "MB", "GB"]
    idx = 0
    val = float(size)
    while val >= 1024 and idx < len(units) - 1:
        val /= 1024.0
        idx += 1
    return f"{val:.1f} {units[idx]}" if idx >= 2 else f"{int(val)} {units[idx]}"


def _resolution_label(height: int) -> Tuple[str, str]:
    if height >= 4320:
        return "8K UHD", "4320p"
    if height >= 2160:
        return "4K UHD", "2160p"
    if height >= 1440:
        return "2K QHD", "1440p"
    if height >= 1080:
        return "Full HD", "1080p"
    if height >= 720:
        return "HD", "720p"
    if height >= 480:
        return "SD", "480p"
    if height >= 360:
        return "360p", "360p"
    return f"{height}p", f"{height}p"


def _simplify_vcodec(vcodec: Optional[str]) -> str:
    if not vcodec or vcodec == "none":
        return ""
    lc = vcodec.lower()
    if lc.startswith("av01"):
        return "AV1"
    if lc.startswith("vp9") or lc.startswith("vp09"):
        return "VP9"
    if lc.startswith("avc1") or "h264" in lc:
        return "H.264"
    if lc.startswith("hev1") or lc.startswith("hvc1"):
        return "HEVC"
    return vcodec.split(".")[0].upper()


def _simplify_acodec(acodec: Optional[str]) -> str:
    if not acodec or acodec == "none":
        return ""
    lc = acodec.lower()
    if "opus" in lc:
        return "Opus"
    if "mp4a" in lc or "aac" in lc:
        return "AAC"
    if "vorbis" in lc:
        return "Vorbis"
    return acodec.split(".")[0].upper()


def is_playlist_url(url: str) -> Tuple[bool, bool]:
    """Return (is_dedicated_playlist, has_list_param)."""
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    has_list = "list" in qs
    is_dedicated = parsed.path.rstrip("/").endswith("/playlist") or (has_list and "v" not in qs)
    return is_dedicated, has_list


def extract_video_id(url: str) -> Optional[str]:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if "youtu.be" in host:
        vid = parsed.path.strip("/").split("/")[0]
        return vid or None
    qs = parse_qs(parsed.query)
    if "v" in qs and qs["v"]:
        return qs["v"][0]
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) >= 2 and parts[0] in ("shorts", "embed", "live", "v"):
        return parts[1]
    return None


def _base_ydl_opts(cookies_browser: Optional[str] = None, cookies_file: Optional[str] = None) -> Dict[str, Any]:
    opts: Dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "nocheckcertificate": True,
        "geo_bypass": True,
    }
    if FFMPEG_DIR:
        opts["ffmpeg_location"] = FFMPEG_DIR
    yt_proxy = _get_yt_proxy()
    if yt_proxy:
        opts["proxy"] = yt_proxy
    env_cookies = (os.environ.get("YT_COOKIES_TXT") or "").strip()
    if env_cookies and not COOKIES_FILE.is_file():
        COOKIES_FILE.write_text(env_cookies, encoding="utf-8")
    render_secret = Path("/etc/secrets/cookies.txt")
    allowed_browsers = {"chrome", "edge", "firefox", "brave", "opera", "vivaldi"}
    if cookies_file and Path(cookies_file).is_file():
        opts["cookiefile"] = cookies_file
    elif COOKIES_FILE.is_file():
        opts["cookiefile"] = str(COOKIES_FILE)
    elif render_secret.is_file():
        opts["cookiefile"] = str(render_secret)
    elif cookies_browser and cookies_browser.lower() in allowed_browsers:
        opts["cookiesfrombrowser"] = (cookies_browser.lower(),)
    return opts


def fetch_media_info(
    url: str,
    force_playlist: bool = False,
    cookies_browser: Optional[str] = None,
    cookies_file: Optional[str] = None,
) -> Dict[str, Any]:
    """Extract rich video or playlist metadata + 4K format matrix."""
    is_dedicated_pl, has_list = is_playlist_url(url)
    treat_as_playlist = force_playlist or is_dedicated_pl

    opts = _base_ydl_opts(cookies_browser=cookies_browser, cookies_file=cookies_file)
    if treat_as_playlist:
        opts["extract_flat"] = "in_playlist"
        opts["noplaylist"] = False
    else:
        opts["noplaylist"] = True

    info, _ = _extract_with_proxy_failover(url, opts, download=False)

    if info.get("id") and info.get("_type") != "playlist" and "entries" not in info:
        _cache_video_info(info["id"], info)

    if info.get("_type") == "playlist" or "entries" in info:
        raw_entries = list(info.get("entries") or [])
        entries = []
        for idx, entry in enumerate(raw_entries, start=1):
            if not entry:
                continue
            eid = entry.get("id") or ""
            eurl = entry.get("url") or entry.get("webpage_url") or (
                f"https://www.youtube.com/watch?v={eid}" if eid else ""
            )
            if eurl and not eurl.startswith("http"):
                eurl = f"https://www.youtube.com/watch?v={eurl}"
            thumbs = entry.get("thumbnails") or []
            thumb = thumbs[-1]["url"] if thumbs else (
                f"https://i.ytimg.com/vi/{eid}/hqdefault.jpg" if eid else ""
            )
            dur = entry.get("duration")
            entries.append({
                "index": idx,
                "id": eid,
                "title": entry.get("title") or f"Video {idx}",
                "url": eurl,
                "duration": dur,
                "duration_str": format_duration(dur),
                "uploader": entry.get("uploader") or entry.get("channel") or "",
                "thumbnail": thumb,
            })
        return {
            "type": "playlist",
            "id": info.get("id"),
            "title": info.get("title") or "YouTube Playlist",
            "uploader": info.get("uploader") or info.get("channel") or "YouTube Creator",
            "webpage_url": info.get("webpage_url") or url,
            "entry_count": len(entries),
            "entries": entries,
            "ffmpeg_available": bool(FFMPEG_PATH),
        }

    return _format_single_video_info(info, url, has_list=has_list)


def _format_single_video_info(info: Dict[str, Any], source_url: str, has_list: bool = False) -> Dict[str, Any]:
    formats = info.get("formats") or []
    if not formats and info.get("url"):
        formats = [{
            "format_id": info.get("format_id") or "direct",
            "ext": info.get("ext") or "mp4",
            "url": info["url"],
            "vcodec": info.get("vcodec") or "avc1",
            "acodec": info.get("acodec") or "mp4a",
            "height": info.get("height") or 720,
            "width": info.get("width") or 1280,
            "fps": info.get("fps") or 30,
            "filesize": info.get("filesize") or info.get("filesize_approx") or 0,
            "http_headers": info.get("http_headers") or {},
        }]
    duration = info.get("duration") or 0

    # Find best audio bitrate/size for combined size estimation
    audio_streams = []
    video_streams = []
    best_audio_size = 0
    best_audio_abr = 160.0

    for f in formats:
        vcodec = f.get("vcodec") or "none"
        acodec = f.get("acodec") or "none"
        fsize = f.get("filesize") or f.get("filesize_approx") or 0
        if not fsize and duration and f.get("tbr"):
            fsize = int((f["tbr"] * 1000 / 8) * duration)

        if vcodec == "none" and acodec != "none":
            abr = f.get("abr") or f.get("tbr") or 0
            if fsize > best_audio_size:
                best_audio_size = fsize
            if abr > best_audio_abr:
                best_audio_abr = abr
            audio_streams.append({
                "format_id": f.get("format_id"),
                "ext": f.get("ext"),
                "acodec": _simplify_acodec(acodec),
                "abr": round(abr) if abr else None,
                "asr": f.get("asr"),
                "filesize": fsize,
                "filesize_str": format_bytes(fsize),
                "format_note": f.get("format_note") or "",
            })
        elif vcodec != "none":
            height = f.get("height") or 0
            width = f.get("width") or 0
            if height < 144:
                continue
            fps = f.get("fps") or 30
            dr = f.get("dynamic_range") or "SDR"
            video_streams.append({
                "format_id": f.get("format_id"),
                "ext": f.get("ext"),
                "height": height,
                "width": width,
                "fps": int(round(fps)) if fps else 30,
                "vcodec": _simplify_vcodec(vcodec),
                "raw_vcodec": vcodec,
                "has_audio": acodec != "none",
                "dynamic_range": dr,
                "tbr": round(f.get("tbr") or 0),
                "filesize": fsize,
                "filesize_str": format_bytes(fsize),
                "format_note": f.get("format_note") or f"{height}p",
            })

    # Group into clean resolution presets (up to 4K / 8K)
    res_map: Dict[int, Dict[str, Any]] = {}
    for vs in video_streams:
        h = vs["height"]
        # Normalize standard heights slightly if aspect differs (e.g. ultrawide 3840x1600 -> width 3840 is 4K!)
        w = vs["width"]
        effective_h = h
        if w >= 3800 and h < 2160:
            effective_h = 2160
        elif w >= 2500 and h < 1440:
            effective_h = 1440
        elif w >= 1900 and h < 1080:
            effective_h = 1080

        entry = res_map.setdefault(effective_h, {
            "height": effective_h,
            "actual_height": h,
            "width": w,
            "codecs": set(),
            "max_fps": 0,
            "hdr": False,
            "max_size": 0,
            "needs_merge": True,
        })
        if vs["vcodec"]:
            entry["codecs"].add(vs["vcodec"])
        if vs["fps"] > entry["max_fps"]:
            entry["max_fps"] = vs["fps"]
        if vs["dynamic_range"] and vs["dynamic_range"].upper() != "SDR":
            entry["hdr"] = True
        est_total = vs["filesize"] + (0 if vs["has_audio"] else best_audio_size)
        if est_total > entry["max_size"]:
            entry["max_size"] = est_total
        if vs["has_audio"]:
            entry["needs_merge"] = False

    presets = []
    for h in sorted(res_map.keys(), reverse=True):
        item = res_map[h]
        badge, short_label = _resolution_label(h)
        presets.append({
            "height": h,
            "badge": badge,
            "label": short_label,
            "resolution": f"{item['width']}×{item['actual_height']}" if item["width"] else short_label,
            "codecs": sorted(item["codecs"]),
            "max_fps": item["max_fps"],
            "hdr": item["hdr"],
            "filesize": item["max_size"],
            "filesize_str": format_bytes(item["max_size"]),
            "is_4k": h >= 2160,
            "is_hd": h >= 720,
        })

    # Deduplicate & sort raw streams
    video_streams.sort(key=lambda x: (x["height"], x["fps"], x["tbr"]), reverse=True)
    audio_streams.sort(key=lambda x: (x["abr"] or 0, x["filesize"]), reverse=True)

    # Subtitles & auto captions
    sub_list = []
    seen_subs = set()
    for lang, items in (info.get("subtitles") or {}).items():
        name = (items[0].get("name") if items else None) or lang
        seen_subs.add((lang, False))
        sub_list.append({"lang": lang, "name": name, "auto": False})
    for lang, items in (info.get("automatic_captions") or {}).items():
        if (lang, False) in seen_subs:
            continue
        name = (items[0].get("name") if items else None) or lang
        sub_list.append({"lang": lang, "name": f"{name} (Auto)", "auto": True})

    # Prioritize English & popular languages at top
    def sub_sort_key(s: Dict[str, Any]) -> Tuple[int, int, str]:
        lang = s["lang"].lower()
        prio = 0 if lang in ("en", "en-us", "en-orig") else (1 if lang.startswith("en") else 2)
        return (1 if s["auto"] else 0, prio, s["name"].lower())

    sub_list.sort(key=sub_sort_key)

    vid = info.get("id") or extract_video_id(source_url) or ""
    thumbnails = []
    if vid:
        thumbnails = [
            {"key": "maxres", "label": "MaxRes (1280×720+)", "url": f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg"},
            {"key": "sd", "label": "Standard (640×480)", "url": f"https://i.ytimg.com/vi/{vid}/sddefault.jpg"},
            {"key": "hq", "label": "High (480×360)", "url": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"},
            {"key": "mq", "label": "Medium (320×180)", "url": f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"},
        ]
    elif info.get("thumbnail"):
        thumbnails = [{"key": "default", "label": "Thumbnail", "url": info["thumbnail"]}]

    chapters = []
    for ch in info.get("chapters") or []:
        chapters.append({
            "title": ch.get("title") or "Chapter",
            "start_time": ch.get("start_time") or 0,
            "end_time": ch.get("end_time") or 0,
            "start_str": format_duration(ch.get("start_time") or 0),
        })

    upload_raw = info.get("upload_date") or ""
    upload_fmt = (
        f"{upload_raw[:4]}-{upload_raw[4:6]}-{upload_raw[6:8]}"
        if len(upload_raw) == 8 else upload_raw
    )

    return {
        "type": "video",
        "id": vid,
        "title": info.get("title") or "YouTube Video",
        "webpage_url": info.get("webpage_url") or source_url,
        "channel": info.get("channel") or info.get("uploader") or "Unknown Channel",
        "channel_url": info.get("channel_url") or info.get("uploader_url") or "",
        "duration": duration,
        "duration_str": format_duration(duration),
        "view_count": info.get("view_count") or 0,
        "like_count": info.get("like_count") or 0,
        "upload_date": upload_fmt,
        "is_live": bool(info.get("is_live")),
        "description": info.get("description") or "",
        "tags": (info.get("tags") or [])[:40],
        "categories": info.get("categories") or [],
        "thumbnail": info.get("thumbnail") or (thumbnails[0]["url"] if thumbnails else ""),
        "thumbnails": thumbnails,
        "chapters": chapters,
        "presets": presets,
        "video_streams": video_streams[:30],
        "audio_streams": audio_streams[:15],
        "subtitles": sub_list[:60],
        "has_playlist": has_list,
        "ffmpeg_available": bool(FFMPEG_PATH),
    }


def _fetch_timedtext_cached(
    url: str,
    lang: str,
    fmt: str,
) -> Optional[Dict[str, Any]]:
    """Fetch subtitle text directly from cached yt-dlp timedtext URLs, falling back off rate-limited proxies."""
    try:
        info = get_video_info_cached(url)
    except Exception:
        return None

    subs_map = info.get("subtitles") or {}
    auto_map = info.get("automatic_captions") or {}
    tracks = subs_map.get(lang) or auto_map.get(lang)
    if not tracks:
        return None

    desired_exts = ["srt", "vtt"] if fmt == "srt" else ["vtt", "srt"]
    chosen = None
    for ext in desired_exts:
        chosen = next((t for t in tracks if (t.get("ext") or "").lower() == ext and t.get("url")), None)
        if chosen:
            break
    if not chosen:
        chosen = next((t for t in tracks if t.get("url")), None)
    if not chosen:
        return None

    track_url = chosen["url"]
    chosen_ext = (chosen.get("ext") or "").lower()
    ordered_proxies = _get_yt_proxies()
    preferred_proxy = info.get("_yt_proxy")
    if preferred_proxy and preferred_proxy in ordered_proxies:
        ordered_proxies = [preferred_proxy] + [p for p in ordered_proxies if p != preferred_proxy]
    attempts: List[Optional[Dict[str, str]]] = [{"http": p, "https": p} for p in ordered_proxies] + [None]

    resp = None
    for proxies in attempts:
        try:
            r = requests.get(track_url, proxies=proxies, timeout=15)
            if r.status_code == 200 and r.text.strip():
                resp = r
                break
            if r.status_code not in (403, 429):
                resp = r
                break
            resp = r
        except Exception:
            continue

    if resp is None or resp.status_code != 200 or not resp.text.strip():
        return None

    raw_text = resp.text
    if fmt in ("srt", "vtt") and chosen_ext != fmt:
        return None
    title = sanitize_filename(info.get("title") or "subtitles")
    out_text = raw_text if fmt in ("srt", "vtt") else _subtitles_to_plain_text(raw_text)
    return {
        "title": title,
        "lang": lang,
        "format": fmt,
        "filename": f"{title}.{lang}.{fmt}",
        "content": out_text,
    }


def fetch_subtitles_content(
    url: str,
    lang: str = "en",
    fmt: str = "txt",
    cookies_browser: Optional[str] = None,
    cookies_file: Optional[str] = None,
) -> Dict[str, Any]:
    """Fetch subtitle tracks via yt-dlp into memory/temp and convert to srt, vtt, or clean txt."""
    fmt = fmt.lower()
    if fmt not in ("srt", "vtt", "txt"):
        fmt = "txt"

    if not cookies_browser and not cookies_file:
        cached_res = _fetch_timedtext_cached(url, lang=lang, fmt=fmt)
        if cached_res is not None:
            return cached_res

    temp_dir = DOWNLOADS_DIR / f"sub_{uuid.uuid4().hex[:8]}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    try:
        opts = _base_ydl_opts(cookies_browser=cookies_browser, cookies_file=cookies_file)
        opts.update({
            "skip_download": True,
            "writesubtitles": True,
            "writeautomaticsub": True,
            "subtitleslangs": [lang],
            "subtitlesformat": "vtt/srt/best",
            "outtmpl": str(temp_dir / "%(title)s.%(ext)s"),
            "noplaylist": True,
        })
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
        title = sanitize_filename(info.get("title") or "subtitles")

        files = list(temp_dir.glob("*.*"))
        if not files:
            raise ValueError(f"No subtitles available for language '{lang}'.")
        sub_file = files[0]
        raw_text = sub_file.read_text(encoding="utf-8", errors="replace")

        if fmt == "vtt" and sub_file.suffix.lower() == ".vtt":
            out_text = raw_text
        elif fmt == "srt" and sub_file.suffix.lower() == ".srt":
            out_text = raw_text
        elif fmt == "srt" and FFMPEG_PATH:
            srt_path = temp_dir / "converted.srt"
            subprocess.run(
                [FFMPEG_PATH, "-y", "-i", str(sub_file), str(srt_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            out_text = srt_path.read_text(encoding="utf-8", errors="replace")
        elif fmt == "vtt" and FFMPEG_PATH:
            vtt_path = temp_dir / "converted.vtt"
            subprocess.run(
                [FFMPEG_PATH, "-y", "-i", str(sub_file), str(vtt_path)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            out_text = vtt_path.read_text(encoding="utf-8", errors="replace")
        else:
            out_text = _subtitles_to_plain_text(raw_text)

        return {
            "title": title,
            "lang": lang,
            "format": fmt,
            "filename": f"{title}.{lang}.{fmt}",
            "content": out_text,
        }
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def _subtitles_to_plain_text(raw: str) -> str:
    """Strip VTT/SRT timestamps, tags, and duplicate rolling lines into clean readable text."""
    lines = raw.splitlines()
    cleaned: List[str] = []
    ts_pattern = re.compile(r"^\d{1,2}:\d{2}:\d{2}[.,]\d{3}\s*-->|^\d{2}:\d{2}[.,]\d{3}\s*-->")
    num_pattern = re.compile(r"^\d+$")
    tag_pattern = re.compile(r"<[^>]+>")

    for line in lines:
        s = line.strip()
        if not s:
            continue
        if s.startswith(("WEBVTT", "Kind:", "Language:", "NOTE", "STYLE")):
            continue
        if num_pattern.match(s) or ts_pattern.match(s):
            continue
        s = tag_pattern.sub("", s).strip()
        if not s:
            continue
        if not cleaned or cleaned[-1] != s:
            cleaned.append(s)

    return "\n".join(cleaned)


class JobManager:
    """Manages asynchronous 4K download, clipping, audio, GIF, and batch jobs."""

    def __init__(self) -> None:
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def create_job(self, tool: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        self._cleanup_old_files()
        job_id = uuid.uuid4().hex[:12]
        job_dir = DOWNLOADS_DIR / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        job = {
            "job_id": job_id,
            "tool": tool,
            "status": "queued",
            "progress": 0.0,
            "speed": "",
            "eta": "",
            "stage": "Initializing task...",
            "title": payload.get("title") or "YouTube Media",
            "filename": None,
            "filepath": None,
            "filesize": 0,
            "filesize_str": "",
            "error": None,
            "created_at": time.time(),
        }
        with self._lock:
            self._jobs[job_id] = job

        t = threading.Thread(
            target=self._run_job,
            args=(job_id, tool, payload, job_dir),
            daemon=True,
        )
        t.start()
        return dict(job)

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def list_jobs(self) -> List[Dict[str, Any]]:
        with self._lock:
            jobs = sorted(self._jobs.values(), key=lambda j: j["created_at"], reverse=True)
            return [dict(j) for j in jobs[:25]]

    def _update(self, job_id: str, **kwargs: Any) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(kwargs)

    def _cleanup_old_files(self, max_age_seconds: int = 3600) -> None:
        now = time.time()
        for child in DOWNLOADS_DIR.iterdir():
            try:
                if now - child.stat().st_mtime > max_age_seconds:
                    if child.is_dir():
                        shutil.rmtree(child, ignore_errors=True)
                    else:
                        child.unlink(missing_ok=True)
            except OSError:
                pass

    def _make_progress_hook(self, job_id: str, prefix: str = ""):
        def hook(d: Dict[str, Any]) -> None:
            status = d.get("status")
            if status == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                downloaded = d.get("downloaded_bytes") or 0
                pct = (downloaded / total * 100.0) if total > 0 else 0.0
                speed = d.get("_speed_str") or format_bytes(d.get("speed")) + "/s" if d.get("speed") else ""
                eta = d.get("_eta_str") or (f"{d.get('eta')}s" if d.get("eta") is not None else "")
                self._update(
                    job_id,
                    status="downloading",
                    progress=round(min(99.0, pct), 1),
                    speed=str(speed).strip(),
                    eta=str(eta).strip(),
                    stage=f"{prefix}Downloading stream ({pct:.1f}%)" if total else f"{prefix}Downloading stream...",
                )
            elif status == "finished":
                self._update(
                    job_id,
                    status="processing",
                    progress=99.0,
                    speed="",
                    eta="",
                    stage=f"{prefix}Merging / processing with FFmpeg...",
                )
        return hook

    def _make_pp_hook(self, job_id: str):
        def hook(d: Dict[str, Any]) -> None:
            if d.get("status") == "started":
                pp = d.get("postprocessor") or "FFmpeg"
                self._update(
                    job_id,
                    status="processing",
                    progress=99.5,
                    stage=f"Running {pp}...",
                )
        return hook

    def _run_job(self, job_id: str, tool: str, payload: Dict[str, Any], job_dir: Path) -> None:
        try:
            if tool == "video":
                out_file = self._process_video(job_id, payload, job_dir)
            elif tool == "audio":
                out_file = self._process_audio(job_id, payload, job_dir)
            elif tool == "clip":
                out_file = self._process_clip(job_id, payload, job_dir)
            elif tool == "gif":
                out_file = self._process_gif(job_id, payload, job_dir)
            elif tool == "playlist":
                out_file = self._process_playlist(job_id, payload, job_dir)
            else:
                raise ValueError(f"Unsupported tool: {tool}")

            fsize = out_file.stat().st_size
            self._update(
                job_id,
                status="completed",
                progress=100.0,
                speed="",
                eta="",
                stage="Ready to save!",
                filename=out_file.name,
                filepath=str(out_file),
                filesize=fsize,
                filesize_str=format_bytes(fsize),
            )
        except Exception as exc:
            self._update(
                job_id,
                status="error",
                stage="Failed",
                error=clean_ytdlp_error(str(exc)),
            )

    def _find_output_file(self, job_dir: Path, prefer_ext: Optional[str] = None) -> Path:
        files = [f for f in job_dir.iterdir() if f.is_file() and not f.name.endswith(".part")]
        if not files:
            raise RuntimeError("No output file produced by yt-dlp / FFmpeg.")
        if prefer_ext:
            matching = [f for f in files if f.suffix.lower().lstrip(".") == prefer_ext.lower()]
            if matching:
                return max(matching, key=lambda p: p.stat().st_size)
        return max(files, key=lambda p: p.stat().st_size)

    def _build_video_format_selector(self, height: int, container: str, codec_pref: str, exact_format_id: Optional[str]) -> str:
        if exact_format_id:
            return f"{exact_format_id}+bestaudio/best"
        h = int(height or 2160)
        if codec_pref == "h264":
            return (
                f"bestvideo[height<={h}][vcodec^=avc]+bestaudio[acodec^=mp4a]/"
                f"bestvideo[height<={h}][vcodec^=avc]+bestaudio/"
                f"bestvideo[height<={h}]+bestaudio/best[height<={h}]"
            )
        if codec_pref == "vp9":
            return (
                f"bestvideo[height<={h}][vcodec^=vp9]+bestaudio/"
                f"bestvideo[height<={h}]+bestaudio/best[height<={h}]"
            )
        if codec_pref == "av1":
            return (
                f"bestvideo[height<={h}][vcodec^=av01]+bestaudio/"
                f"bestvideo[height<={h}]+bestaudio/best[height<={h}]"
            )
        if container == "mp4":
            return (
                f"bestvideo[height<={h}]+bestaudio[ext=m4a]/"
                f"bestvideo[height<={h}]+bestaudio/best[height<={h}]"
            )
        return f"bestvideo[height<={h}]+bestaudio/best[height<={h}]/best"

    def _process_video(self, job_id: str, payload: Dict[str, Any], job_dir: Path) -> Path:
        url = payload["url"]
        height = int(payload.get("height") or 2160)
        container = (payload.get("container") or "mp4").lower()
        if container not in ("mp4", "mkv", "webm"):
            container = "mp4"
        codec_pref = (payload.get("codec_pref") or "auto").lower()
        exact_format_id = payload.get("format_id") or None

        fmt_selector = self._build_video_format_selector(height, container, codec_pref, exact_format_id)
        outtmpl = str(job_dir / f"%(title).100s [{height}p].%(ext)s")

        postprocessors = []
        if payload.get("embed_chapters"):
            postprocessors.append({"key": "FFmpegMetadata", "add_chapters": True, "add_metadata": True})

        opts = _base_ydl_opts(
            cookies_browser=payload.get("cookies_browser"),
            cookies_file=payload.get("cookies_file"),
        )
        opts.update({
            "format": fmt_selector,
            "merge_output_format": container,
            "outtmpl": outtmpl,
            "noplaylist": True,
            "progress_hooks": [self._make_progress_hook(job_id)],
            "postprocessor_hooks": [self._make_pp_hook(job_id)],
        })

        if payload.get("embed_subs") and container in ("mp4", "mkv"):
            opts["writesubtitles"] = True
            opts["writeautomaticsub"] = True
            opts["subtitleslangs"] = [payload.get("sub_lang") or "en"]
            postprocessors.append({"key": "FFmpegEmbedSubtitle"})

        if payload.get("embed_thumbnail") and container in ("mp4", "mkv"):
            opts["writethumbnail"] = True
            postprocessors.append({"key": "EmbedThumbnail"})

        if postprocessors:
            opts["postprocessors"] = postprocessors

        info, _ = _extract_with_proxy_failover(url, opts, download=True)
        self._update(job_id, title=info.get("title") or payload.get("title") or "Video")

        return self._find_output_file(job_dir, prefer_ext=container)

    def _process_audio(self, job_id: str, payload: Dict[str, Any], job_dir: Path) -> Path:
        url = payload["url"]
        audio_fmt = (payload.get("audio_format") or "mp3").lower()
        if audio_fmt not in ("mp3", "m4a", "flac", "wav", "opus"):
            audio_fmt = "mp3"
        bitrate = str(payload.get("bitrate") or "320")
        embed_thumb = bool(payload.get("embed_thumbnail", True)) and audio_fmt in ("mp3", "m4a", "flac", "opus")

        postprocessors: List[Dict[str, Any]] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": audio_fmt,
                "preferredquality": bitrate,
            },
            {"key": "FFmpegMetadata", "add_metadata": True},
        ]
        if embed_thumb:
            postprocessors.append({"key": "EmbedThumbnail"})

        opts = _base_ydl_opts(
            cookies_browser=payload.get("cookies_browser"),
            cookies_file=payload.get("cookies_file"),
        )
        opts.update({
            "format": "bestaudio/best",
            "outtmpl": str(job_dir / "%(title).100s.%(ext)s"),
            "noplaylist": True,
            "writethumbnail": embed_thumb,
            "postprocessors": postprocessors,
            "progress_hooks": [self._make_progress_hook(job_id)],
            "postprocessor_hooks": [self._make_pp_hook(job_id)],
        })

        info, _ = _extract_with_proxy_failover(url, opts, download=True)
        self._update(job_id, title=info.get("title") or "Audio")

        return self._find_output_file(job_dir, prefer_ext=audio_fmt)

    def _process_clip(self, job_id: str, payload: Dict[str, Any], job_dir: Path) -> Path:
        if not FFMPEG_PATH:
            raise RuntimeError("FFmpeg is required for clipping videos.")
        url = payload["url"]
        start_sec = parse_timestamp(payload.get("start_time", 0))
        end_sec = parse_timestamp(payload.get("end_time", 15))
        if end_sec <= start_sec:
            raise ValueError("End time must be greater than start time.")

        height = int(payload.get("height") or 2160)
        container = (payload.get("container") or "mp4").lower()
        if container not in ("mp4", "mkv", "webm"):
            container = "mp4"

        fmt_selector = self._build_video_format_selector(height, container, "auto", None)
        s_tag = format_duration(start_sec).replace(":", "-")
        e_tag = format_duration(end_sec).replace(":", "-")
        outtmpl = str(job_dir / f"%(title).80s [clip {s_tag} to {e_tag}].%(ext)s")

        self._update(job_id, status="downloading", stage=f"Downloading clip {s_tag} -> {e_tag} at up to {height}p...")

        opts = _base_ydl_opts(
            cookies_browser=payload.get("cookies_browser"),
            cookies_file=payload.get("cookies_file"),
        )
        opts.update({
            "format": fmt_selector,
            "merge_output_format": container,
            "outtmpl": outtmpl,
            "noplaylist": True,
            "download_ranges": download_range_func(None, [(start_sec, end_sec)]),
            "force_keyframes_at_cuts": True,
            "progress_hooks": [self._make_progress_hook(job_id)],
            "postprocessor_hooks": [self._make_pp_hook(job_id)],
        })

        info, _ = _extract_with_proxy_failover(url, opts, download=True)
        self._update(job_id, title=f"{info.get('title', 'Clip')} (Clip)")

        return self._find_output_file(job_dir, prefer_ext=container)

    def _process_gif(self, job_id: str, payload: Dict[str, Any], job_dir: Path) -> Path:
        if not FFMPEG_PATH:
            raise RuntimeError("FFmpeg is required for GIF creation.")
        url = payload["url"]
        start_sec = parse_timestamp(payload.get("start_time", 0))
        end_sec = parse_timestamp(payload.get("end_time", 8))
        if end_sec <= start_sec:
            raise ValueError("End time must be greater than start time.")
        if end_sec - start_sec > 45:
            raise ValueError("GIF duration cannot exceed 45 seconds to keep file size reasonable.")

        fps = max(5, min(30, int(payload.get("fps") or 15)))
        width = max(240, min(1280, int(payload.get("width") or 640)))

        raw_dir = job_dir / "raw"
        raw_dir.mkdir(exist_ok=True)

        self._update(job_id, status="downloading", stage="Fetching video segment for GIF...")
        opts = _base_ydl_opts(
            cookies_browser=payload.get("cookies_browser"),
            cookies_file=payload.get("cookies_file"),
        )
        opts.update({
            "format": "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
            "merge_output_format": "mp4",
            "outtmpl": str(raw_dir / "%(title).80s.%(ext)s"),
            "noplaylist": True,
            "download_ranges": download_range_func(None, [(start_sec, end_sec)]),
            "force_keyframes_at_cuts": True,
            "progress_hooks": [self._make_progress_hook(job_id)],
        })

        info, _ = _extract_with_proxy_failover(url, opts, download=True)
        title = sanitize_filename(info.get("title") or "animation")
        self._update(job_id, title=f"{title} (GIF)")

        src_video = self._find_output_file(raw_dir)
        gif_path = job_dir / f"{title}.gif"

        self._update(job_id, status="processing", progress=99.0, stage="Rendering palette-optimized GIF...")
        vf = f"fps={fps},scale={width}:-1:flags=lanczos,split[s0][s1];[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=5"
        subprocess.run(
            [FFMPEG_PATH, "-y", "-i", str(src_video), "-vf", vf, "-loop", "0", str(gif_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        shutil.rmtree(raw_dir, ignore_errors=True)
        return gif_path

    def _process_playlist(self, job_id: str, payload: Dict[str, Any], job_dir: Path) -> Path:
        items = payload.get("items") or []
        if not items:
            raise ValueError("No playlist videos selected.")

        mode = (payload.get("mode") or "video").lower()
        height = int(payload.get("height") or 1080)
        audio_fmt = (payload.get("audio_format") or "mp3").lower()
        pl_title = sanitize_filename(payload.get("title") or "youtube_playlist")

        batch_dir = job_dir / "items"
        batch_dir.mkdir(exist_ok=True)

        total = len(items)
        downloaded_files: List[Path] = []

        for idx, item in enumerate(items, start=1):
            item_url = item.get("url")
            if not item_url:
                continue
            item_title = item.get("title") or f"Video {idx}"
            prefix = f"[{idx}/{total}] {item_title[:28]} — "
            self._update(
                job_id,
                status="downloading",
                progress=round(((idx - 1) / total) * 100, 1),
                stage=f"{prefix}Starting...",
            )

            opts = _base_ydl_opts(
                cookies_browser=payload.get("cookies_browser"),
                cookies_file=payload.get("cookies_file"),
            )
            opts["noplaylist"] = True
            opts["progress_hooks"] = [self._make_progress_hook(job_id, prefix=prefix)]

            if mode == "audio":
                opts.update({
                    "format": "bestaudio/best",
                    "outtmpl": str(batch_dir / f"{idx:02d} - %(title).80s.%(ext)s"),
                    "postprocessors": [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": audio_fmt,
                            "preferredquality": "320",
                        },
                        {"key": "FFmpegMetadata", "add_metadata": True},
                    ],
                })
            else:
                opts.update({
                    "format": self._build_video_format_selector(height, "mp4", "auto", None),
                    "merge_output_format": "mp4",
                    "outtmpl": str(batch_dir / f"{idx:02d} - %(title).80s [{height}p].%(ext)s"),
                })

            before = set(batch_dir.iterdir())
            _extract_with_proxy_failover(item_url, opts, download=True)
            after = set(batch_dir.iterdir())
            new_files = [p for p in (after - before) if p.is_file()]
            downloaded_files.extend(new_files)

        if not downloaded_files:
            raise RuntimeError("No files were downloaded from the playlist.")

        if len(downloaded_files) == 1:
            target = job_dir / downloaded_files[0].name
            shutil.move(str(downloaded_files[0]), str(target))
            shutil.rmtree(batch_dir, ignore_errors=True)
            return target

        zip_path = job_dir / f"{pl_title} ({len(downloaded_files)} items).zip"
        self._update(job_id, status="processing", progress=99.0, stage="Creating ZIP archive...")
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zf:
            for f in sorted(downloaded_files):
                zf.write(f, arcname=f.name)
        shutil.rmtree(batch_dir, ignore_errors=True)
        return zip_path


def download_and_convert_thumbnail(thumb_url: str, title: str, fmt: str = "jpg") -> Tuple[bytes, str, str]:
    """Download a YouTube thumbnail (falling back from maxres to hq on 404) and convert via Pillow."""
    candidates = [thumb_url]
    if "/maxresdefault.jpg" in thumb_url:
        candidates.append(thumb_url.replace("/maxresdefault.jpg", "/sddefault.jpg"))
        candidates.append(thumb_url.replace("/maxresdefault.jpg", "/hqdefault.jpg"))
    elif "/sddefault.jpg" in thumb_url:
        candidates.append(thumb_url.replace("/sddefault.jpg", "/hqdefault.jpg"))

    resp = None
    for cand in candidates:
        r = requests.get(cand, timeout=15)
        if r.status_code == 200 and r.content:
            resp = r
            break
        resp = r
    if resp is None:
        raise RuntimeError("Failed to download thumbnail.")
    resp.raise_for_status()

    fmt = fmt.lower()
    if fmt not in ("jpg", "png", "webp"):
        fmt = "jpg"

    safe_name = sanitize_filename(title or "thumbnail")
    if fmt == "jpg" and (resp.headers.get("Content-Type", "").lower().startswith("image/jpeg") or thumb_url.lower().endswith(".jpg")):
        return resp.content, f"{safe_name}.jpg", "image/jpeg"

    img = Image.open(io.BytesIO(resp.content)).convert("RGB")
    buf = io.BytesIO()
    if fmt == "jpg":
        img.save(buf, format="JPEG", quality=95)
        return buf.getvalue(), f"{safe_name}.jpg", "image/jpeg"
    if fmt == "png":
        img.save(buf, format="PNG")
        return buf.getvalue(), f"{safe_name}.png", "image/png"
    img.save(buf, format="WEBP", quality=95)
    return buf.getvalue(), f"{safe_name}.webp", "image/webp"


def _format_effective_height(f: Dict[str, Any]) -> int:
    h = f.get("height") or 0
    w = f.get("width") or 0
    if w >= 3800 and h < 2160:
        return 2160
    if w >= 2500 and h < 1440:
        return 1440
    if w >= 1900 and h < 1080:
        return 1080
    return h


def pick_best_audio_stream(formats: List[Dict[str, Any]], prefer_ext: Optional[str] = None) -> Dict[str, Any]:
    audio_only = [
        f for f in formats
        if (f.get("vcodec") in (None, "none")) and (f.get("acodec") not in (None, "none")) and f.get("url")
    ]
    if not audio_only:
        raise ValueError("No downloadable audio stream found.")
    if prefer_ext:
        matching = [f for f in audio_only if (f.get("ext") or "").lower() == prefer_ext.lower()]
        if matching:
            audio_only = matching
    return max(audio_only, key=lambda f: (f.get("abr") or f.get("tbr") or 0, f.get("filesize") or 0))


def pick_video_and_audio_streams(
    formats: List[Dict[str, Any]],
    height: int = 2160,
    container: str = "mp4",
    codec_pref: str = "auto",
    format_id: Optional[str] = None,
) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
    if format_id:
        exact = next((f for f in formats if f.get("format_id") == format_id and f.get("url")), None)
        if not exact:
            raise ValueError(f"Format ID '{format_id}' not found.")
        if exact.get("acodec") not in (None, "none"):
            return exact, None
        prefer_audio = "webm" if container == "webm" else "m4a"
        return exact, pick_best_audio_stream(formats, prefer_ext=prefer_audio)

    video_streams = [
        f for f in formats
        if (f.get("vcodec") not in (None, "none")) and f.get("url") and (_format_effective_height(f) >= 144)
    ]
    if not video_streams:
        raise ValueError("No downloadable video streams found.")

    eligible = [f for f in video_streams if _format_effective_height(f) <= height]
    if not eligible:
        eligible = video_streams

    if container == "webm":
        webm_only = [f for f in eligible if "vp9" in (f.get("vcodec") or "").lower() or "av01" in (f.get("vcodec") or "").lower()]
        if webm_only:
            eligible = webm_only

    if codec_pref == "h264":
        c_match = [f for f in eligible if "avc" in (f.get("vcodec") or "").lower()]
        if c_match:
            eligible = c_match
    elif codec_pref == "vp9":
        c_match = [f for f in eligible if "vp9" in (f.get("vcodec") or "").lower()]
        if c_match:
            eligible = c_match
    elif codec_pref == "av1":
        c_match = [f for f in eligible if "av01" in (f.get("vcodec") or "").lower()]
        if c_match:
            eligible = c_match

    # Prefer highest effective height, then fps, then bitrate
    best_video = max(
        eligible,
        key=lambda f: (
            _format_effective_height(f),
            f.get("fps") or 0,
            f.get("tbr") or 0,
        ),
    )

    if best_video.get("acodec") not in (None, "none") and container == (best_video.get("ext") or "").lower():
        return best_video, None

    prefer_audio = "webm" if container == "webm" else "m4a"
    best_audio = pick_best_audio_stream(formats, prefer_ext=prefer_audio)
    return best_video, best_audio


def _ffmpeg_headers_str(fmt_dict: Dict[str, Any]) -> str:
    hdrs = fmt_dict.get("http_headers") or {}
    return "".join(f"{k}: {v}\r\n" for k, v in hdrs.items())


def iter_direct_stream(
    stream_url: str,
    headers: Optional[Dict[str, str]] = None,
    chunk_size: int = 65536,
    proxy: Optional[str] = None,
):
    """Yield chunks directly from an upstream media URL."""
    chosen_proxy = proxy if proxy is not None else _get_yt_proxy()
    proxies = {"http": chosen_proxy, "https": chosen_proxy} if chosen_proxy else None
    with requests.get(stream_url, headers=headers or {}, proxies=proxies, stream=True, timeout=30) as resp:
        resp.raise_for_status()
        for chunk in resp.iter_content(chunk_size=chunk_size):
            if chunk:
                yield chunk


def iter_ffmpeg_stream(cmd: List[str], chunk_size: int = 65536, proxy: Optional[str] = None):
    """Run an FFmpeg command writing to pipe:1 and stream chunks immediately."""
    chosen_proxy = proxy if proxy is not None else _get_yt_proxy()
    env = None
    if chosen_proxy:
        env = os.environ.copy()
        env["http_proxy"] = chosen_proxy
        env["https_proxy"] = chosen_proxy
        env["HTTP_PROXY"] = chosen_proxy
        env["HTTPS_PROXY"] = chosen_proxy
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=chunk_size,
        env=env,
    )
    try:
        while True:
            chunk = proc.stdout.read(chunk_size)
            if not chunk:
                break
            yield chunk
    finally:
        if proc.poll() is None:
            proc.kill()
        try:
            proc.stdout.close()
        except Exception:
            pass
        try:
            proc.stderr.close()
        except Exception:
            pass
        proc.wait()


def build_video_stream_spec(
    url: str,
    video_id: Optional[str] = None,
    height: int = 2160,
    container: str = "mp4",
    codec_pref: str = "auto",
    format_id: Optional[str] = None,
) -> Dict[str, Any]:
    container = container.lower() if container.lower() in ("mp4", "mkv", "webm") else "mp4"
    info = get_video_info_cached(url, video_id=video_id)
    stream_proxy = info.get("_yt_proxy") or _get_yt_proxy()
    title = sanitize_filename(info.get("title") or "video")
    formats = info.get("formats") or []
    v, a = pick_video_and_audio_streams(formats, height=height, container=container, codec_pref=codec_pref, format_id=format_id)

    eff_h = _format_effective_height(v)
    filename = f"{title} [{eff_h}p].{container}"
    mime_map = {"mp4": "video/mp4", "mkv": "video/x-matroska", "webm": "video/webm"}
    mime = mime_map[container]

    if a is None:
        return {
            "mode": "direct",
            "url": v["url"],
            "headers": v.get("http_headers") or {},
            "filesize": v.get("filesize") or v.get("filesize_approx"),
            "filename": filename,
            "mime": mime,
            "proxy": stream_proxy,
        }

    if not FFMPEG_PATH:
        raise RuntimeError("FFmpeg is required to merge HD/4K video and audio.")

    v_hdrs = _ffmpeg_headers_str(v)
    a_hdrs = _ffmpeg_headers_str(a)
    cmd = [
        FFMPEG_PATH, "-loglevel", "error",
        "-probesize", "131072", "-analyzeduration", "200000",
        "-headers", v_hdrs, "-i", v["url"],
        "-probesize", "32768", "-analyzeduration", "100000",
        "-headers", a_hdrs, "-i", a["url"],
        "-c", "copy",
        "-metadata", f"title={info.get('title') or title}",
    ]
    if container == "mp4":
        cmd += ["-f", "mp4", "-movflags", "frag_keyframe+empty_moov+default_base_moof", "-flush_packets", "1"]
    elif container == "mkv":
        cmd += ["-f", "matroska", "-flush_packets", "1"]
    else:
        cmd += ["-f", "webm", "-flush_packets", "1"]
    cmd.append("pipe:1")

    return {
        "mode": "ffmpeg",
        "cmd": cmd,
        "filename": filename,
        "mime": mime,
        "proxy": stream_proxy,
    }


def build_audio_stream_spec(
    url: str,
    video_id: Optional[str] = None,
    audio_format: str = "mp3",
    bitrate: str = "320",
) -> Dict[str, Any]:
    audio_format = audio_format.lower()
    if audio_format not in ("mp3", "m4a", "flac", "wav", "opus"):
        audio_format = "mp3"
    info = get_video_info_cached(url, video_id=video_id)
    stream_proxy = info.get("_yt_proxy") or _get_yt_proxy()
    title = sanitize_filename(info.get("title") or "audio")
    formats = info.get("formats") or []

    prefer_ext = "m4a" if audio_format == "m4a" else ("webm" if audio_format == "opus" else None)
    a = pick_best_audio_stream(formats, prefer_ext=prefer_ext)
    filename = f"{title}.{audio_format}"

    mime_map = {
        "mp3": "audio/mpeg",
        "m4a": "audio/mp4",
        "flac": "audio/flac",
        "wav": "audio/wav",
        "opus": "audio/ogg",
    }
    mime = mime_map[audio_format]

    # Direct instant stream for native M4A without transcode
    if audio_format == "m4a" and (a.get("ext") or "").lower() == "m4a":
        return {
            "mode": "direct",
            "url": a["url"],
            "headers": a.get("http_headers") or {},
            "filesize": a.get("filesize") or a.get("filesize_approx"),
            "filename": filename,
            "mime": mime,
            "proxy": stream_proxy,
        }

    if not FFMPEG_PATH:
        raise RuntimeError("FFmpeg is required for audio conversion.")

    a_hdrs = _ffmpeg_headers_str(a)
    cmd = [
        FFMPEG_PATH, "-loglevel", "error",
        "-probesize", "32768", "-analyzeduration", "100000",
        "-headers", a_hdrs, "-i", a["url"],
        "-vn",
        "-metadata", f"title={info.get('title') or title}",
        "-metadata", f"artist={info.get('channel') or info.get('uploader') or ''}",
    ]
    br = f"{int(bitrate or 320)}k" if str(bitrate or "").isdigit() and int(bitrate) > 0 else "320k"
    if audio_format == "mp3":
        cmd += ["-c:a", "libmp3lame", "-b:a", br, "-f", "mp3", "-flush_packets", "1"]
    elif audio_format == "m4a":
        cmd += ["-c:a", "aac", "-b:a", br, "-f", "mp4", "-movflags", "frag_keyframe+empty_moov+default_base_moof", "-flush_packets", "1"]
    elif audio_format == "flac":
        cmd += ["-c:a", "flac", "-f", "flac", "-flush_packets", "1"]
    elif audio_format == "wav":
        cmd += ["-c:a", "pcm_s16le", "-f", "wav", "-flush_packets", "1"]
    else:
        cmd += ["-c:a", "libopus", "-b:a", br, "-f", "ogg", "-flush_packets", "1"]
    cmd.append("pipe:1")

    return {
        "mode": "ffmpeg",
        "cmd": cmd,
        "filename": filename,
        "mime": mime,
        "proxy": stream_proxy,
    }


def build_clip_stream_spec(
    url: str,
    video_id: Optional[str] = None,
    start_time: str = "0",
    end_time: str = "15",
    height: int = 1080,
    container: str = "mp4",
) -> Dict[str, Any]:
    if not FFMPEG_PATH:
        raise RuntimeError("FFmpeg is required for clipping videos.")
    start_sec = parse_timestamp(start_time)
    end_sec = parse_timestamp(end_time)
    if end_sec <= start_sec:
        raise ValueError("End time must be greater than start time.")

    container = container.lower() if container.lower() in ("mp4", "mkv", "webm") else "mp4"
    info = get_video_info_cached(url, video_id=video_id)
    stream_proxy = info.get("_yt_proxy") or _get_yt_proxy()
    title = sanitize_filename(info.get("title") or "clip")
    v, a = pick_video_and_audio_streams(info.get("formats") or [], height=height, container=container)

    s_tag = format_duration(start_sec).replace(":", "-")
    e_tag = format_duration(end_sec).replace(":", "-")
    filename = f"{title} [clip {s_tag} to {e_tag}].{container}"
    mime = {"mp4": "video/mp4", "mkv": "video/x-matroska", "webm": "video/webm"}[container]
    dur = end_sec - start_sec

    v_hdrs = _ffmpeg_headers_str(v)
    cmd = [
        FFMPEG_PATH, "-loglevel", "error",
        "-ss", str(start_sec), "-t", str(dur),
        "-probesize", "131072", "-analyzeduration", "200000",
        "-headers", v_hdrs, "-i", v["url"],
    ]
    if a is not None:
        a_hdrs = _ffmpeg_headers_str(a)
        cmd += [
            "-ss", str(start_sec), "-t", str(dur),
            "-probesize", "32768", "-analyzeduration", "100000",
            "-headers", a_hdrs, "-i", a["url"],
        ]
    cmd += ["-c", "copy"]
    if container == "mp4":
        cmd += ["-f", "mp4", "-movflags", "frag_keyframe+empty_moov+default_base_moof", "-flush_packets", "1"]
    elif container == "mkv":
        cmd += ["-f", "matroska", "-flush_packets", "1"]
    else:
        cmd += ["-f", "webm", "-flush_packets", "1"]
    cmd.append("pipe:1")

    return {
        "mode": "ffmpeg",
        "cmd": cmd,
        "filename": filename,
        "mime": mime,
        "proxy": stream_proxy,
    }


def convert_local_media(
    input_path: Path,
    orig_name: str,
    action: str,
    target_format: str = "mp3",
    bitrate: str = "320",
    scale_height: str = "720",
    start_time: str = "",
    end_time: str = "",
) -> Tuple[Path, str, str]:
    """Convert, trim, mute, compress, or GIF-ify an uploaded audio/video file via FFmpeg."""
    if not FFMPEG_PATH:
        raise RuntimeError("FFmpeg is required for local file conversion.")

    stem = sanitize_filename(Path(orig_name).stem or "converted")
    out_dir = input_path.parent
    action = (action or "convert").lower()
    target_format = (target_format or "mp3").lower()
    br = f"{int(bitrate)}k" if str(bitrate).isdigit() and int(bitrate) > 0 else "320k"

    if action == "gif":
        out_path = out_dir / f"{stem}.gif"
        vf = "fps=15,scale=640:-1:flags=lanczos,split[s0][s1];[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse"
        cmd = [FFMPEG_PATH, "-y"]
        if start_time:
            cmd += ["-ss", str(parse_timestamp(start_time))]
        if end_time:
            cmd += ["-to", str(parse_timestamp(end_time))]
        cmd += ["-i", str(input_path), "-vf", vf, "-loop", "0", str(out_path)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_path, out_path.name, "image/gif"

    if action == "mute":
        out_path = out_dir / f"{stem} [muted].mp4"
        cmd = [FFMPEG_PATH, "-y", "-i", str(input_path), "-c:v", "copy", "-an", str(out_path)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_path, out_path.name, "video/mp4"

    if action == "trim":
        s_sec = parse_timestamp(start_time or "0")
        e_sec = parse_timestamp(end_time or "10")
        if e_sec <= s_sec:
            raise ValueError("End time must be greater than start time.")
        ext = Path(orig_name).suffix.lower().lstrip(".")
        if ext not in ("mp4", "mkv", "webm", "mp3", "m4a", "wav"):
            ext = "mp4"
        out_path = out_dir / f"{stem} [trimmed].{ext}"
        cmd = [FFMPEG_PATH, "-y", "-ss", str(s_sec), "-to", str(e_sec), "-i", str(input_path), "-c", "copy", str(out_path)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        mime = "audio/mpeg" if ext == "mp3" else "video/mp4"
        return out_path, out_path.name, mime

    if action == "compress":
        h = int(scale_height) if str(scale_height).isdigit() else 720
        out_path = out_dir / f"{stem} [{h}p].mp4"
        cmd = [
            FFMPEG_PATH, "-y", "-i", str(input_path),
            "-vf", f"scale=-2:'min({h},ih)'",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
            "-c:a", "aac", "-b:a", "128k",
            str(out_path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return out_path, out_path.name, "video/mp4"

    # Audio/Video format conversion
    if target_format not in ("mp3", "wav", "flac", "m4a", "opus", "mp4"):
        target_format = "mp3"
    out_path = out_dir / f"{stem}.{target_format}"
    cmd = [FFMPEG_PATH, "-y", "-i", str(input_path)]
    if target_format == "mp3":
        cmd += ["-vn", "-c:a", "libmp3lame", "-b:a", br]
        mime = "audio/mpeg"
    elif target_format == "wav":
        cmd += ["-vn", "-c:a", "pcm_s16le"]
        mime = "audio/wav"
    elif target_format == "flac":
        cmd += ["-vn", "-c:a", "flac"]
        mime = "audio/flac"
    elif target_format == "m4a":
        cmd += ["-vn", "-c:a", "aac", "-b:a", br]
        mime = "audio/mp4"
    elif target_format == "opus":
        cmd += ["-vn", "-c:a", "libopus", "-b:a", br]
        mime = "audio/ogg"
    else:
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "192k"]
        mime = "video/mp4"

    cmd.append(str(out_path))
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_path, out_path.name, mime


def process_local_image(
    raw_bytes: bytes,
    orig_name: str,
    action: str = "convert",
    target_format: str = "webp",
    quality: int = 85,
    width: int = 1280,
    ratio: str = "16:9",
    transform: str = "rotate90",
    effect: str = "grayscale",
) -> Tuple[bytes, str, str]:
    """Convert, compress, resize, crop, rotate/flip, or filter an image in memory via Pillow."""
    img = Image.open(io.BytesIO(raw_bytes))
    img = ImageOps.exif_transpose(img)
    stem = sanitize_filename(Path(orig_name).stem or "image")
    action = (action or "convert").lower()
    out_fmt = (target_format or Path(orig_name).suffix.lstrip(".") or "png").lower()
    if out_fmt == "jpeg":
        out_fmt = "jpg"
    if out_fmt not in ("jpg", "png", "webp", "bmp", "ico"):
        out_fmt = "png"

    if action == "compress":
        if out_fmt not in ("jpg", "webp"):
            out_fmt = "webp"
    elif action == "resize":
        w = max(32, min(8000, int(width or 1280)))
        if img.width > 0:
            new_h = max(1, int(round(img.height * (w / img.width))))
            img = img.resize((w, new_h), Image.Resampling.LANCZOS)
    elif action == "crop":
        ratio_map = {"16:9": (16, 9), "9:16": (9, 16), "1:1": (1, 1), "4:5": (4, 5)}
        rw, rh = ratio_map.get(ratio, (16, 9))
        cur_w, cur_h = img.size
        target_ratio = rw / rh
        cur_ratio = cur_w / cur_h
        if cur_ratio > target_ratio:
            new_w = int(round(cur_h * target_ratio))
            left = (cur_w - new_w) // 2
            img = img.crop((left, 0, left + new_w, cur_h))
        else:
            new_h = int(round(cur_w / target_ratio))
            top = (cur_h - new_h) // 2
            img = img.crop((0, top, cur_w, top + new_h))
    elif action == "transform":
        if transform == "rotate90":
            img = img.rotate(-90, expand=True)
        elif transform == "rotate180":
            img = img.rotate(180, expand=True)
        elif transform == "rotate270":
            img = img.rotate(90, expand=True)
        elif transform == "fliph":
            img = ImageOps.mirror(img)
        elif transform == "flipv":
            img = ImageOps.flip(img)
    elif action == "filter":
        if effect == "grayscale":
            img = ImageOps.grayscale(img)
        elif effect == "blur":
            img = img.filter(ImageFilter.GaussianBlur(radius=4))
        elif effect == "sharpen":
            img = img.filter(ImageFilter.SHARPEN)

    if out_fmt in ("jpg", "bmp") and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")

    buf = io.BytesIO()
    q = max(10, min(100, int(quality or 85)))
    if out_fmt == "jpg":
        img.save(buf, format="JPEG", quality=q, optimize=True)
        mime = "image/jpeg"
    elif out_fmt == "webp":
        img.save(buf, format="WEBP", quality=q)
        mime = "image/webp"
    elif out_fmt == "bmp":
        img.save(buf, format="BMP")
        mime = "image/bmp"
    elif out_fmt == "ico":
        ico_img = img.copy()
        ico_img.thumbnail((256, 256))
        ico_img.save(buf, format="ICO")
        mime = "image/x-icon"
    else:
        img.save(buf, format="PNG", optimize=True)
        mime = "image/png"

    return buf.getvalue(), f"{stem}.{out_fmt}", mime


job_manager = JobManager()
