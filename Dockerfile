# syntax=docker/dockerfile:1
# TODO: append @sha256:<digest> to both FROM lines (see README).
FROM python:3.13.18-alpine3.25 AS build
WORKDIR /src
COPY requirements.txt ./
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt \
    && /opt/venv/bin/pip uninstall -y pip

FROM python:3.13.18-alpine3.25
ARG VERSION=dev
LABEL org.opencontainers.image.title="devops-task" \
      org.opencontainers.image.description="Small observable web service" \
      org.opencontainers.image.version="${VERSION}"
# The runtime needs no package installer: less to attack and to scan.
RUN pip uninstall -y pip && adduser -D -H -u 10001 app
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_VERSION="${VERSION}"
WORKDIR /srv
COPY --from=build /opt/venv /opt/venv
COPY app ./app
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 CMD ["python", "-m", "app", "healthcheck"]
CMD ["python", "-m", "app"]
