# Use official secure, lightweight Python runtime as base image
FROM python:3.11-slim AS builder

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on

WORKDIR /app

# Copy pyproject.toml to install project dependencies
COPY pyproject.toml .

# Install dependencies including streamlit and plotly into builder env
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# Final stage
FROM python:3.11-slim AS final

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Create a secure, non-privileged system user for Streamlit
RUN groupadd -g 10002 appgroup && \
    useradd -u 10002 -g appgroup -m -s /bin/bash appuser

WORKDIR /app

# Copy dependencies and libraries from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy Streamlit frontend app source files
COPY frontend /app/frontend

# Grant appuser ownership of the working directory
RUN chown -R appuser:appgroup /app

USER appuser

# Expose Streamlit default port
EXPOSE 8501

# Health check using Streamlit's official internal healthcheck endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

# Start Streamlit application, binding to all interfaces
ENTRYPOINT ["streamlit", "run", "frontend/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
