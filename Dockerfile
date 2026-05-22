# 后端
FROM python:3.11-slim AS backend

WORKDIR /app/backend

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# 前端构建
FROM node:20-alpine AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ .
RUN npm run build

# Nginx 运行
FROM nginx:alpine AS production

COPY --from=backend /app/backend /app/backend
COPY --from=frontend-build /app/frontend/dist /usr/share/nginx/html

COPY nginx.conf /etc/nginx/conf.d/default.conf

# 安装 Python 运行时
RUN apk add --no-cache python3 py3-pip && \
    pip3 install --no-cache-dir fastapi uvicorn psutil openai python-dotenv pyyaml httpx python-multipart websockets

EXPOSE 80

CMD ["sh", "-c", "uvicorn app.backend.app.main:app --host 0.0.0.0 --port 8000 --app-dir /app & nginx -g 'daemon off;'"]
