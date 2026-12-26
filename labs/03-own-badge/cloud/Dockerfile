FROM python:3.13-slim
RUN pip install --no-cache-dir fastapi==0.168.4 uvicorn==0.58.0 joserfc==1.8.0
WORKDIR /app
COPY orders.py orders.json keys.json ./
CMD ["sh", "-c", "exec uvicorn orders:app --host 0.0.0.0 --port ${PORT:-8080}"]
