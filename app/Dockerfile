FROM python:3.13-slim

# No pip install step: the app only uses the standard library.
WORKDIR /app
COPY metrics.py server.py ./

# Fixed numeric user, so runAsNonRoot in the Deployment can verify it.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER 10001

# The Deployment mounts the root filesystem read-only, so skip .pyc files.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    FAIL_RATE=0
EXPOSE 8080

CMD ["python", "server.py"]
