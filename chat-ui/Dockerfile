FROM python:3.12-slim
ENV OLLAMA_URL=http://192.168.55.52:11434 \
    CHAT_MODEL=qwen3:8b \
    PORT=80 \
    PYTHONUNBUFFERED=1
WORKDIR /srv
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ .
EXPOSE 80
CMD ["python", "server.py"]
