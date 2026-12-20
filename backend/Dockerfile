FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/storage/chroma_db \
             /app/storage/uploads/manuals \
             /app/storage/uploads/bills \
             /app/storage/uploads/temp_sessions

ENV PYTHONUNBUFFERED=1

# Hugging Face Spaces expects port 7860
EXPOSE 7860

# Keep single-worker (--workers 1) because embedded SQLite and ChromaDB PersistentClient are not multi-process safe.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers", "--workers", "1"]
