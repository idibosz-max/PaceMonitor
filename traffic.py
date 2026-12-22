"""Run on the host after Prometheus starts scraping."""
import time
from http.client import HTTPConnection

for i in range(60):
    path = "/pace?km=0&minutes=20" if i % 5 == 4 else "/pace?km=5&minutes=24"
    client = HTTPConnection("127.0.0.1", 8000, timeout=5)
    client.request("GET", path)
    response = client.getresponse()
    print(i+1, response.status, response.read().decode(), flush=True)
    client.close()
    time.sleep(1)
