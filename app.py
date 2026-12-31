import os, re, uuid, shutil, ipaddress, socket
from pathlib import Path
from urllib.parse import urlparse
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl
import yt_dlp

APP_DIR = Path(__file__).parent
DOWNLOAD_DIR = APP_DIR / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)
MAX_FILE_BYTES = 500 * 1024 * 1024  # 500 MB per download
ALLOWED_HOSTS = {
    "youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com",
    "vimeo.com", "www.vimeo.com", "dailymotion.com", "www.dailymotion.com",
    "facebook.com", "www.facebook.com", "instagram.com", "www.instagram.com",
    "tiktok.com", "www.tiktok.com", "x.com", "twitter.com"
}

app = FastAPI(title="VideoPull MVP")

class URLRequest(BaseModel):
    url: HttpUrl

def validate_url(raw_url: str):
    p = urlparse(raw_url)
    if p.scheme != "https" or not p.hostname:
        raise HTTPException(400, "Please use a valid HTTPS video URL.")
    host = p.hostname.lower().rstrip(".")
    if not any(host == d or host.endswith("." + d) for d in ALLOWED_HOSTS):
        raise HTTPException(400, "This source is not enabled in the MVP.")
    try:
        for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM):
            ip = ipaddress.ip_address(item[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise HTTPException(400, "Private network URLs are not allowed.")
    except socket.gaierror:
        raise HTTPException(400, "Could not resolve the video website.")
    return raw_url

def ydl_options(extra=None):
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 15,
        "retries": 1,
        "nocheckcertificate": False,
    }
    if extra:
        opts.update(extra)
    return opts

@app.get("/api/health")
def health():
    return {"ok": True, "name": "VideoPull MVP"}

@app.post("/api/analyze")
def analyze(req: URLRequest):
    url = validate_url(str(req.url))
    try:
        with yt_dlp.YoutubeDL(ydl_options({"skip_download": True})) as ydl:
            info = ydl.extract_info(url, download=False)
        formats = []
        seen = set()
        for f in info.get("formats", []):
            if not f.get("url") or f.get("vcodec") == "none":
                continue
            height = f.get("height")
            if not height:
                continue
            label = f"{height}p"
            if label in seen:
                continue
            seen.add(label)
            formats.append({"format_id": f.get("format_id"), "label": label, "height": height})
        formats.sort(key=lambda x: x["height"], reverse=True)
        if not formats:
            raise HTTPException(422, "No downloadable video formats were found.")
        return {
            "title": info.get("title", "Video")[:180],
            "duration": info.get("duration"),
            "thumbnail": info.get("thumbnail"),
            "formats": formats[:12],
            "notice": "Only public videos you own or have permission to download. DRM and login-protected content are not supported."
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Could not read this video. The site may block downloads or require access.")

@app.post("/api/download")
def download(req: URLRequest, format_id: str):
    url = validate_url(str(req.url))
    job = uuid.uuid4().hex
    outtmpl = str(DOWNLOAD_DIR / f"{job}.%(ext)s")
    opts = ydl_options({
        "format": f"{format_id}+bestaudio/best",
        "outtmpl": outtmpl,
        "merge_output_format": "mp4",
        "max_filesize": MAX_FILE_BYTES,
    })
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
        path = Path(filename)
        if not path.exists():
            candidates = list(DOWNLOAD_DIR.glob(job + ".*"))
            path = candidates[0] if candidates else path
        if not path.exists() or path.stat().st_size > MAX_FILE_BYTES:
            raise HTTPException(413, "File unavailable or larger than the 500 MB MVP limit.")
        safe_title = re.sub(r"[^A-Za-z0-9._-]+", "_", info.get("title", "video"))[:70] or "video"
        return FileResponse(path, filename=f"{safe_title}{path.suffix}", media_type="application/octet-stream", background=None)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "Download failed. This source or format may not be available.")
    finally:
        # FileResponse sends after handler returns; cleanup is intentionally deferred.
        pass

app.mount("/", StaticFiles(directory=APP_DIR / "static", html=True), name="static")
