FROM python:3.13-slim
RUN pip install --no-cache-dir fastapi==0.168.4 uvicorn==0.58.0 httpx==0.28.1
WORKDIR /app
COPY mailbox.py smallgate.py ./
CMD ["sh", "-c", "exec uvicorn ${APP:-mailbox}:app --host 0.0.0.0 --port ${PORT:-8080}"]
