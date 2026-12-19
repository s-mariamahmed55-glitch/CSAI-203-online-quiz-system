FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV HOST=0.0.0.0 \
    PORT=5000 \
    FLASK_DEBUG=0 \
    DATABASE_PATH=/app/data/quiz_system.db

RUN mkdir -p /app/data

EXPOSE 5000

CMD ["python", "app.py"]
