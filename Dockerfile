FROM node:20-bookworm-slim AS web-build

WORKDIR /src/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build


FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CATALOGUE_WEB_DIST=/opt/catalogue/web-dist

WORKDIR /opt/catalogue/app
COPY app/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

COPY app/ /opt/catalogue/app/
COPY --from=web-build /src/web/dist /opt/catalogue/web-dist

EXPOSE 10000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
