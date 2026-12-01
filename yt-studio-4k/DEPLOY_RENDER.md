# Deploying YT4K Studio on Render

This project is pre-configured for **Render** using Docker so both **FFmpeg** and **Python 3.12 + yt-dlp** install automatically.

## Included Deployment Files
- `Dockerfile` — Installs `ffmpeg`, Python 3.12, and `requirements.txt`, and runs `python app.py` on `0.0.0.0:$PORT`.
- `render.yaml` — Render Blueprint (`runtime: docker`, `healthCheckPath: /api/health`).
- `.dockerignore` & `.gitignore` — Excludes cache, temporary downloads, and local messages.

## Steps to Deploy on Render
1. **Create a GitHub Repository** (e.g., `yt4k-studio`) and upload/push all files from `yt-studio-4k` (you can upload directly in GitHub's web UI via **Add file → Upload files**, or push with Git).
2. **Sign in to Render** (`https://dashboard.render.com`):
   - Click **New + → Blueprint** (or **New + → Web Service**), connect your GitHub repository, and select it.
   - Render detects `render.yaml` and `Dockerfile` automatically:
     - **Runtime:** Docker
     - **Health Check Path:** `/api/health`
3. **Click Deploy**:
   - Render builds the Docker image (typically 2–3 minutes) and brings your live `https://<your-app>.onrender.com` URL online.

## Important Notes for Production
- **Free Tier Sleep:** Render's Free Web Service spins down after ~15 minutes of inactivity and wakes up on the next request (~30s cold start).
- **Ephemeral Filesystem:** Converted files and `downloads/` are temporary (the app streams directly to the browser and cleans up temp files automatically).
- **YouTube Datacenter IP Limits:** On cloud datacenter IPs (like Render), YouTube may occasionally rate-limit unauthenticated requests. Your **Audio/Video Converters**, **Image Tools**, **Text Tools**, **PDF Tools (`rprpdf.onrender.com`)**, and **Growth Tools** work 100% independently without YouTube rate limits.
