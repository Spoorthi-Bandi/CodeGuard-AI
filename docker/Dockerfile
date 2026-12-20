
FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOME=/tmp

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir fastapi "uvicorn[standard]"

COPY backend ./backend
COPY src ./src
COPY datasets ./datasets

EXPOSE 8000

CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-10000}"]