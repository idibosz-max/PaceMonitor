# Pace Monitor

A local ESOF401 reference lab. A runner who covers 5 km in 24 minutes averages 4:48 per km. This service calculates that pace, counts successful and rejected requests, and records structured events. It uses Python's built-in HTTP server for a local demonstration only.

## Start from a clean checkout

Install Docker with Compose v2 and Python 3.12. Run commands in the directory containing docker-compose.yml. Use python3 on Linux or py on Windows if needed.

1. Create a plain text file named .env next to docker-compose.yml. Use two lines as shown below. Replace both values locally. Choose a unique alphanumeric password. Keep .env out of Git.
   
       DEMO_NAME=Your first name
       GRAFANA_PASSWORD=ChooseYourOwnLocalPassword

2. In monitoring/dashboard.json replace Local demo in the title with your first name. Avoid publishing a student ID or private information.
3. Run the following commands.

       python -m unittest -v
       docker compose config --quiet
       docker compose up -d --build
       docker compose ps

4. Open [health](http://127.0.0.1:8000/health) and [Prometheus targets](http://127.0.0.1:9090/targets). Wait for pace to be UP.
5. Run `python traffic.py`. Open [Pace Monitor](http://127.0.0.1:3000/d/pace-demo/pace-monitor) and sign in as admin with the local password. If redirected, search Dashboards for Pace Monitor. Allow two scrape intervals for updates.

## Check the result

| GET request | Expected response |
|---|---|
| [/pace?km=5&minutes=24](http://127.0.0.1:8000/pace?km=5&minutes=24) | 200 and 4:48 per km |
| [/pace?km=0&minutes=20](http://127.0.0.1:8000/pace?km=0&minutes=20) | 400 with input guidance |
| [/health](http://127.0.0.1:8000/health) | 200 with status and demo name |
| [/metrics](http://127.0.0.1:8000/metrics) | Prometheus text counters |

One traffic run increases /pace counts by 48 valid and 12 invalid requests. Manual calls also count. Scrapes are excluded and health probes have their own route. Counters reset on API restart. Run `docker compose logs --tail=20 api` for INFO and WARNING. The internal failure test simulates an exception and emits ERROR without exposing a failure endpoint.

## Architecture

![Local and CI data flow](architecture.png)

Compose provides DNS by service name. Prometheus pulls from api:8000 every five seconds. Grafana queries http://prometheus:9090 through the provisioned pace-prom source. The provider loads the dashboard JSON. Logs stay on stdout. No separate logging or tracing phase is claimed.

## Pipeline and recovery

The workflow in .github/workflows/ci.yml compiles Python, runs tests, builds an image and starts a temporary stack. It checks health, a conversion, a successful scrape and the dashboard API before cleanup. It does not publish a permanent website or image. No cloud account or repository secrets are required.

For an optional outage drill, run `docker compose stop api`, wait about 45 seconds and inspect [Alerts](http://127.0.0.1:9090/alerts). Run `docker compose start api` and confirm recovery. This rule has no external notification channel.

If a panel is empty, check targets, generate traffic, and inspect `docker compose logs grafana prometheus`. If the password changed after startup, recreate the disposable lab. Run `docker compose down -v` to remove this stack and its local demonstration data. Save evidence first.

This is an AI-generated study reference. Follow the course rules for individual implementation and disclosure.
