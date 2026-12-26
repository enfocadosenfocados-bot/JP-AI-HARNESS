FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl ffmpeg sqlite3 ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY services/freefall-windows /app/services/freefall-windows

RUN pip install --no-cache-dir \
    mcp uvicorn pillow mss yt-dlp openpyxl pypdf reportlab httpx beautifulsoup4 tabulate

ENV PYTHONPATH=/app/services/freefall-windows/src
ENV FREEFALL_WIN_HOST=0.0.0.0
ENV FREEFALL_WIN_PORT=4849

EXPOSE 4849
CMD ["python", "-m", "freefall.win_bridge_api"]
