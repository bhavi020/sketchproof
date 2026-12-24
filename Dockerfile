FROM node:24-bookworm-slim AS frontend
WORKDIR /build
COPY web/package*.json ./
RUN npm ci
COPY web/ .
RUN npm run build

FROM python:3.13-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && python -m playwright install --with-deps chromium \
    && useradd --create-home --uid 10001 studio
COPY sketchproof ./sketchproof
COPY --from=frontend /build/dist ./web/dist
USER studio
EXPOSE 8774
CMD ["uvicorn","sketchproof.app:app","--host","0.0.0.0","--port","8774"]

