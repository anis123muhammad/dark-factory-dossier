FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=8080

WORKDIR /srv

# All runtime dependencies are installed at build time; at run time the only outbound
# network is the provider endpoints (spec §2).
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app

RUN useradd --create-home --uid 10001 dossier
USER dossier

EXPOSE 8080
CMD ["sh", "-c", "exec uvicorn app.asgi:app --host 0.0.0.0 --port \"${PORT:-8080}\" --workers 1 --no-access-log"]
