# Bản deploy: 1 container, 1 cổng ($PORT), dữ liệu ở /data (gắn ổ đĩa vào đây để không mất tài khoản và chuyến đi).
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=web /web/dist web/dist
ENV PYTHONUTF8=1 PYTHONUNBUFFERED=1 DATA_DIR=/data PORT=8000 SESSION_HTTPS_ONLY=1 LLM_PER_DAY=200 FASTEMBED_CACHE_PATH=/app/.fastembed
# Tải model và dựng chỉ mục kho tri thức ngay khi build: khởi động nhanh, không phụ thuộc mạng
RUN export DB_PATH=/tmp/build.db && python -m agent.db.init && python scripts/load_destination.py hue --complete \
    && python -m agent.src.rag.ingest && rm -f /tmp/build.db* \
    && useradd --create-home app && mkdir -p /data && chown -R app /app /data
USER app
EXPOSE 8000
CMD ["python", "run.py", "--prod"]
