FROM python:3.11-slim

WORKDIR /app

# System deps:
#   gcc / libpq-dev  — PostgreSQL driver (psycopg2)
#   libgl1 / libglib2.0-0 / libsm6 / libxext6 / libxrender1 — OpenCV headless
#   libgomp1         — PyTorch / YOLO threading
#   wget             — ultralytics auto-downloads (YOLO weights fallback)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev \
    libgl1 libglib2.0-0 libsm6 libxext6 libxrender1 \
    libgomp1 wget \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
