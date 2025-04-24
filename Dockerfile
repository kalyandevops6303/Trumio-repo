# Use a smaller base image
FROM python:3.10-slim AS builder

WORKDIR /code

# Set environment variables for security, performance, and unbuffered output
ENV PYTHONDONTWRITEBYTECODE 1 \
    PYTHONUNBUFFERED 1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_DEFAULT_TIMEOUT=100

# Install gcc and other dependencies, then remove them after use
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        sqlite3=3.40.1-2+deb12u1 \
        openssl=3.0.15-1~deb12u1 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install setuptools
RUN pip install --no-cache-dir \
    pip==23.3 \
    setuptools==70.0.0 \
    wheel==0.45.1

COPY ./requirements.txt /code/requirements.txt

# Install requirements and remove unnecessary files
RUN pip install --no-cache-dir -r /code/requirements.txt \
    && find /usr/local -depth \
    \( \
    \( -type d -a \( -name test -o -name tests \) \) \
    -o \
    \( -type f -a \( -name '*.pyc' -o -name '*.pyo' \) \) \
    \) -exec rm -rf '{}' +

# Multi-stage build
FROM python:3.10-slim

WORKDIR /code

# Copy the entire Python install directory from the previous stage
COPY --from=builder /usr/local /usr/local

# Upgrade packages, install tini, create a non-root user, and clean up
RUN set -ex \
    && apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y sqlite3=3.40.1-2+deb12u1 openssl=3.0.15-1~deb12u1 tini \
    && addgroup --system --gid 1001 appgroup \
    && adduser --system --uid 1001 --gid 1001 --no-create-home appuser \
    && apt-get autoremove -y \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy the application code
COPY ./app /code/app

# add read, write and execute permission for /home
#RUN chmod -R 777 /home

# Switch to the non-root user
USER appuser

# Set tini as the entry point
ENTRYPOINT ["/usr/bin/tini", "--"]

# The CMD instruction should come last
CMD ["uvicorn", "app.main:app", "--proxy-headers", "--host", "0.0.0.0", "--timeout-keep-alive", "5", "--timeout-graceful-shutdown", "15", "--port", "4000"]
