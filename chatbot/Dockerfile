# Ollama + qwen3:8b image (compatible with wslc / Docker)
# The model (~5.2GB) is pulled into the image at build time, so it is ready to use as soon as the container starts.

FROM ollama/ollama:latest

ARG MODEL=qwen3:8b
ENV OLLAMA_HOST=0.0.0.0:11434 \
    OLLAMA_KEEP_ALIVE=24h \
    DEFAULT_MODEL=${MODEL}

# Start a temporary server during the build, pull the model, then shut the server down
RUN ollama serve > /tmp/ollama.log 2>&1 & \
    pid=$! ; \
    for i in $(seq 1 60); do ollama list > /dev/null 2>&1 && break; sleep 1; done ; \
    ollama pull "${MODEL}" && \
    kill $pid && wait $pid 2>/dev/null ; \
    ollama_ok=$(ls /root/.ollama/models/manifests 2>/dev/null) ; \
    test -n "$ollama_ok" || (cat /tmp/ollama.log && exit 1)

EXPOSE 11434

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD ollama list > /dev/null 2>&1 || exit 1

# Reuse the base image's ENTRYPOINT (/bin/ollama)
CMD ["serve"]
