FROM python:3.11-slim AS builder

WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim AS runtime

RUN useradd --create-home --shell /bin/bash deskmind
WORKDIR /app

COPY --from=builder /install /usr/local
COPY app/ app/
COPY data/ data/
COPY knowledge-base/ knowledge-base/
COPY prompts/ prompts/
COPY alembic.ini .
COPY alembic/ alembic/

RUN chown -R deskmind:deskmind /app
USER deskmind

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.api.main:app --host 0.0.0.0 --port 8000"]
