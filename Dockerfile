# PINS (roadmap 37, ~/docker I320): the base by digest (the tag it follows is the comment;
# scripts/bump_pins.py moves it), uv by version + installer sha256 (the same values as CI;
# tests/test_ci_pins.py holds them equal), and every Python package from uv.lock.
# The apt layer below is NOT pinned on purpose (item 36): it must pick up Debian's fixes.
# FROM python:3.12-slim
FROM python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

# apt-get upgrade: pull Debian security updates the base image may lag behind
# (Trivy fails the build on fixed HIGH/CRITICAL CVEs in base-layer packages).
# APT_REFRESH (item 36): CI passes the UTC date. CI's layer cache keys a RUN on its text, so
# without it this layer stayed cached for weeks and never took a security update.
ARG APT_REFRESH=unset
RUN echo "apt refresh: ${APT_REFRESH}" \
    && apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends \
    curl \
    # Chromium runtime deps (Debian trixie names — playwright install-deps uses Ubuntu names)
    libasound2t64 \
    libatk-bridge2.0-0 \
    libatk1.0-0 \
    libatspi2.0-0 \
    libcairo2 \
    libcups2t64 \
    libdbus-1-3 \
    libdrm2 \
    libgbm1 \
    libglib2.0-0t64 \
    libnspr4 \
    libnss3 \
    libpango-1.0-0 \
    libx11-6 \
    libxcb1 \
    libxcomposite1 \
    libxdamage1 \
    libxext6 \
    libxfixes3 \
    libxkbcommon0 \
    libxrandr2 \
    fonts-liberation \
    fonts-unifont \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# From the lock: `uv sync --frozen` installs exactly what uv.lock pins for the runtime
# dependencies (no dev/lint groups). UV_PROJECT_ENVIRONMENT=/usr/local is the image's own
# python, where `pip install` put them; --inexact leaves the base image's pip alone. uv is
# used here and deleted in the same layer.
ARG UV_VERSION=0.13.13
ARG UV_INSTALLER_SHA256=6a1d7a83617dc91eaf8a991bc49a9995582d729805fb49eccc4706e9066c0f4d
COPY pyproject.toml uv.lock scripts/install_uv.sh ./
RUN UV_VERSION="${UV_VERSION}" UV_INSTALLER_SHA256="${UV_INSTALLER_SHA256}" \
    sh ./install_uv.sh /tmp/uv \
 && UV_PROJECT_ENVIRONMENT=/usr/local UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy \
    /tmp/uv/uv sync --frozen --inexact --no-dev --no-cache --compile-bytecode \
 && rm -rf /tmp/uv ./install_uv.sh ./pyproject.toml ./uv.lock

# Install Playwright Chromium to a world-readable path so non-root user can run it
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN playwright install chromium \
    && chmod -R o+rx /ms-playwright

COPY VERSION* ./
COPY app/ ./app/

RUN useradd --uid 1000 --no-create-home --shell /sbin/nologin happenhere \
    && mkdir -p /app/data \
    && chown -R happenhere /app

USER happenhere

EXPOSE 8080

ENV PYTHONUNBUFFERED=1
ENV CONFIG_PATH=/app/config.yml

ARG BUILD_VERSION=dev
LABEL org.opencontainers.image.title="happenhere" \
      org.opencontainers.image.description="Local events aggregator: venue sources to a public events page and calendar feeds" \
      org.opencontainers.image.version="${BUILD_VERSION}"

# Run with an init as PID 1 (compose `init: true`, `docker run --init`): uvicorn does not reap
# the Chromium helpers that outlive their parent, and they stay as zombies (roadmap item 20).
# Proxy headers are trusted only from FORWARDED_ALLOW_IPS (uvicorn's env var; default
# 127.0.0.1). Set it to the reverse proxy's address, never "*".
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers"]
