# RateShield — single multi-stage Dockerfile for API + web.
# Use: docker compose up --build

# ---------- API ----------
FROM python:3.11-slim AS api

WORKDIR /app
ENV PYTHONUNBUFFERED=1

COPY server/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server/app ./app
COPY server/alembic.ini ./alembic.ini
COPY server/alembic ./alembic
COPY server/pytest.ini ./pytest.ini

EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]

# ---------- Web (build) ----------
FROM node:20-alpine AS web-build

WORKDIR /app
COPY client/package.json ./
RUN npm install
COPY client/ .
ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# ---------- Web (serve) ----------
FROM nginx:1.27-alpine AS web

COPY client/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=web-build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
