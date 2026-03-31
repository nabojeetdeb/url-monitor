# url-monitor
Url Monitor Project

URL Monitor - Simple Kubernetes + Prometheus Demo
What this project does
This is a small Python based application that keeps checking a list of URLs every 30 seconds and records how long each request takes.
It exposes these timings as metrics, which can be scraped by tools like Prometheus.
In simple terms:
It acts like a watchdog that keeps visiting websites and noting how fast they respond.
________________________________________
How it works
1.	The app starts and opens a small HTTP server on port 8000
2.	It reads a list of URLs from a config file (provided via Kubernetes ConfigMap)
3.	Each url has its own timeout and interval between checks, default 30 seconds:
o	It sends a request to each URL
o	Measures how long it takes
o	Stores that timing as a metric
o	It also report status of last check as (success or failure)
4.	These metrics are exposed at:
/metrics
5.	Anyone (or Prometheus) can hit this endpoint to see the data
________________________________________
Technologies used
•	Python (simple script)
•	Docker (containerization)
•	Kubernetes (deployment)
•	Prometheus metrics format


________________________________________
mkdir url-monitor && cd url-monitor
________________________________________
vi app.py
import time
import requests
import yaml
import os
from prometheus_client import start_http_server, Histogram

CONFIG_PATH = "/config/urls.yaml"

LATENCY = Histogram(
    "url_request_latency_seconds",
    "Latency of HTTP requests",
    ["url", "status"]
)

def load_urls():
    with open(CONFIG_PATH, "r") as f:
        data = yaml.safe_load(f)
    return data.get("urls", [])


def check_url(url_config):
    url = url_config.get("url")
    timeout = url_config.get("timeout", 5)

    start = time.time()

    try:

        response = requests.get(url, timeout=timeout, verify=False)
        latency = time.time() - start

        if response.status_code < 400:
            LATENCY.labels(url=url, status="success").observe(latency)
        else:
            LATENCY.labels(url=url, status="failure").observe(latency)

    except Exception:
        latency = time.time() - start
        LATENCY.labels(url=url, status="failure").observe(latency)


def run():
    last_run = {}

    while True:
        urls = load_urls()
        current_time = time.time()

        for url_config in urls:
            url = url_config.get("url")
            interval = url_config.get("interval", 30)


            if url not in last_run or (current_time - last_run[url] >= interval):
                check_url(url_config)
                last_run[url] = current_time

        time.sleep(1)


if __name__ == "__main__":
    start_http_server(8000, addr="0.0.0.0")
    run()
________________________________________
vi requirements.txt
requests
pyyaml
prometheus_client
________________________________________
vi dockerfile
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
________________________________________
1. Build Docker image
docker build -t url-monitor:latest .
________________________________________
2. Push to Docker Hub
docker login -u nabojeet
docker tag url-monitor:latest nabojeet/url-monitor:latest
docker push nabojeet/url-monitor:latest
________________________________________
3. Kubernetes Manifests
vi configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: url-config
data:
  urls.yaml: |
    urls:
      - url: https://www.google.com
        timeout: 3
        interval: 30
      - url: https://www.example.com
        timeout: 1
        interval: 10
      - url: https://www.nabojeet.com
        timeout: 3
        interval: 20
________________________________________
vi deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: url-monitor
spec:
  replicas: 1
  selector:
    matchLabels:
      app: url-monitor
  template:
    metadata:
      labels:
        app: url-monitor
    spec:
      containers:
      - name: app
        image: nabojeet/url-monitor:latest
        imagePullPolicy: Always
        ports:
        - containerPort: 8000
        volumeMounts:
        - name: config
          mountPath: /config
        resources:
          requests:
            memory: "64Mi"
            cpu: "100m"
          limits:
            memory: "128Mi"
            cpu: "200m"
        readinessProbe:
          httpGet:
            path: /metrics
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
        livenessProbe:
          httpGet:
            path: /metrics
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 20
      volumes:
      - name: config
        configMap:
          name: url-config
________________________________________
vi service.yaml
apiVersion: v1
kind: Service
metadata:
  name: url-monitor
spec:
  selector:
    app: url-monitor
  ports:
    - port: 8000
      targetPort: 8000
________________________________________
4. Deploy in Kubernetes
Apply:
kubectl apply -f configmap.yaml
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
________________________________________
5. Access metrics
Using (port-forward):
kubectl port-forward service/url-monitor 8000:8000
curl localhost:8000/metrics


