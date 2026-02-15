FROM python:3.11-slim

WORKDIR /app

# Upgrade pip and set timeout/retry options
RUN pip install --upgrade pip && \
    pip install --default-timeout=100 --retries 5 --no-cache-dir pip

COPY requirements.txt .

# Install dependencies with increased timeout and retries
RUN pip install --default-timeout=100 --retries 5 --no-cache-dir -r requirements.txt || \
    pip install --default-timeout=200 --retries 10 --no-cache-dir -r requirements.txt

COPY main.py .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8006"]

