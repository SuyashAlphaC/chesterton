FROM node:24-bookworm-slim AS ui
WORKDIR /build
COPY web/package*.json ./
RUN npm ci
COPY web ./
RUN npm run build

FROM python:3.12-slim
RUN pip install --no-cache-dir uv==0.9.22 && useradd -m worker && mkdir /data && chown worker /data
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY app ./app
COPY fixtures ./fixtures
COPY --from=ui /build/dist ./web/dist
ENV CHESTERTON_DB=/data/chesterton.sqlite
USER worker
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"]
CMD [".venv/bin/uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
