FROM node:22-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MESH_DB=/data/mesh.db
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home signet && mkdir /data && chown signet:signet /data
COPY backend/ backend/
COPY --from=ui /ui/dist/ frontend/dist/
USER signet
EXPOSE 8000
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
