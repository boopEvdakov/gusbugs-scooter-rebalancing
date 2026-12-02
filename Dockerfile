# Scooter rebalancing: map app, test API, shared-benchmark live mode.
#   docker compose up --build        ->  http://127.0.0.1:8000/live.html
FROM python:3.11-slim

WORKDIR /app
# the server needs numpy only (matplotlib is for the offline plots in scooter_ai/)
RUN pip install --no-cache-dir "numpy>=1.24"

COPY . .

ENV HOST=0.0.0.0 \
    PORT=8000 \
    PYTHONIOENCODING=utf-8 \
    PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"
CMD ["python", "server/app.py"]
