FROM python:3.11-slim
WORKDIR /app 
RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates && \
    update-ca-certificates && \
    rm -rf /var/lib/apt/lists/*
COPY requirements.txt . 
RUN pip install --no-cache-dir -r requirements.txt 
COPY app.py . 
RUN useradd -m appuser 
USER appuser 
CMD ["python", "app.py"]
