FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_CONFIG=production \
    PORT=8000

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY config.py run.py wsgi.py ./
COPY app ./app
COPY migrations ./migrations

EXPOSE 8000

CMD ["sh", "-c", "flask --app wsgi:app db upgrade && exec gunicorn --bind 0.0.0.0:${PORT:-8000} --workers 2 --threads 4 --timeout 60 wsgi:app"]
