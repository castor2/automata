FROM nginx:1.27-alpine
ENV OLLAMA_URL=http://192.168.55.52:11434 \
    CHAT_MODEL=qwen3:8b
COPY public/ /usr/share/nginx/html/
COPY templates/ /etc/nginx/templates/
COPY docker-entrypoint.d/40-chat-config.sh /docker-entrypoint.d/40-chat-config.sh
EXPOSE 80
