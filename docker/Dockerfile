
FROM python:3.10-slim

RUN groupadd --gid 10001 runner && \
    useradd --uid 10001 --gid 10001 \
    --no-create-home --shell /usr/sbin/nologin runner

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOME=/tmp

WORKDIR /workspace

USER 10001:10001
