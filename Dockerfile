FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV HOST=0.0.0.0 \
    PORT=5000 \
    APP_CONFIG=production \
    DATABASE_PATH=/app/data/quiz_system.db

RUN mkdir -p /app/data

EXPOSE 5000

# The production configuration refuses to start without SECRET_KEY,
# so pass it at run time:  docker run -e SECRET_KEY=... -p 5000:5000 csai203-quiz
CMD ["python", "app.py"]
