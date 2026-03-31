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
