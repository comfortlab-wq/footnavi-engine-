# ── 予備：Render の Python ネイティブ環境で OpenCV の読込に失敗する場合に使う ──
# Render の Web Service 作成時に Runtime を「Docker」にすると本ファイルが使われます。
FROM python:3.11-slim

# OpenCV 実行に必要なシステムライブラリ
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Render は $PORT を渡す
ENV PORT=8000
CMD ["sh", "-c", "uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000}"]
