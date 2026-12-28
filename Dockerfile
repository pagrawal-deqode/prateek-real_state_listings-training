FROM python:3.10-slim

# ------------------------------------------
# Python configuration
# ------------------------------------------

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /real-estate-listings-backend

# ------------------------------------------
# System dependencies
# ------------------------------------------

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# ------------------------------------------
# Python dependencies
# ------------------------------------------

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ------------------------------------------
# Application source code
# ------------------------------------------

COPY . .

# ------------------------------------------
# Non-root application user
# ------------------------------------------

RUN useradd --create-home appuser \
    && chown -R appuser:appuser /real-estate-listings-backend

USER appuser

# ------------------------------------------
# Port
# ------------------------------------------

EXPOSE 8000

# ------------------------------------------
# Production server
# ------------------------------------------

CMD ["gunicorn", \
     "app.main:app", \
     "--worker-class", \
     "uvicorn_worker.UvicornWorker", \
     "--workers", "2", \
     "--bind", "0.0.0.0:8000", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]