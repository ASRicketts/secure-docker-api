# Base: slim Python
FROM python:3.12-slim

# Avoid bytecode and output buffering
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set a non-root user for better security
RUN useradd -m appuser
WORKDIR /app

# Install security updates and minimal build tools
RUN apt-get update && apt-get upgrade -y && \
    apt-get install -y --no-install-recommends build-essential && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY secure_app ./secure_app

# Expose port
ENV APP_HOST=0.0.0.0
ENV APP_PORT=8080

# Switch to non-root
USER appuser

# Default command uses gunicorn (production-grade server)
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:8080", "secure_app.app:app"]
