# Syahmi Vendor Stall

**DevOps Essentials Practical Test: Docker and Docker Hub**  
**Student:** Syahmi Bin Muhammad Shamsul  
**Student ID:** 52224224168  
**Institution:** Universiti Kuala Lumpur, Malaysian Institute of Information Technology (UniKL MIIT)  
**Course:** IIB32303 DevOps Essentials

## Project Overview

Syahmi Vendor Stall is a containerised Malaysian food-ordering demonstration built with Flask, SQLite, MQTT, and Docker Compose. Customers can submit test orders, track delivery progress, and view simulated refrigerator temperature readings. A Google Sites website embeds the locally hosted application through an HTTPS tunnel.

The project was developed from scratch because the starter application referenced by the assignment was not provided. The `broken/` deployment is a **self-created troubleshooting demonstration**, not an examiner-supplied starter.

## Features

- Food and drinks menu with prices in Malaysian ringgit (RM)
- Online ordering with SQLite order history
- MQTT-based order status simulation: `placed` → `preparing` → `out_for_delivery` → `delivered`
- Simulated refrigerator telemetry approximately every five seconds
- High-temperature alerts after three consecutive readings above the configured threshold
- Authenticated Mosquitto broker with anonymous access disabled
- Docker Compose deployment with health checks, a shared network, and persistent named volumes
- Docker Hub image releases and a Google Sites customer interface

## Technologies

| Component | Technology |
|---|---|
| Ordering website | Python, Flask, Gunicorn |
| Order database | SQLite |
| Message broker | Eclipse Mosquitto (MQTT) |
| IoT simulation | Python, Paho MQTT |
| Containers | Docker, Docker Compose |
| Image registry | Docker Hub |
| Customer website | Google Sites |
| Public HTTPS access for demonstration | Cloudflare Quick Tunnel |

## System Architecture

```text
Google Sites
   |  embedded HTTPS pages
Cloudflare Quick Tunnel
   |
Flask web application (port 8080) ---- SQLite (/data/orders.db)
   |
   | MQTT
   v
Mosquitto broker (port 1883)
   |                         |
Fridge simulator        Delivery simulator
(temperature/alerts)    (order status updates)
```

The four Compose services communicate on a user-defined Docker network. The web service publishes new orders and subscribes to delivery statuses and fridge telemetry. The delivery simulator subscribes to new orders and publishes their progress.

## Project Structure

```text
Syahmi Vendor Stall V2/
├── web/
│   ├── app.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .dockerignore
├── fridge-sim/
│   ├── fridge.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .dockerignore
├── delivery-sim/
│   ├── delivery.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .dockerignore
├── mosquitto/
│   └── mosquitto.conf
├── broken/                 # Self-created troubleshooting demonstration
├── docker-compose.yml
├── .env.example
├── .gitignore
├── links.txt
└── README.md
```

Private files such as `.env`, `broken/.env`, and `mosquitto/passwd` are intentionally excluded from version control.

## Docker Hub Images

- [Ordering web application](https://hub.docker.com/r/mikazemimi/stall-web): `mikazemimi/stall-web:1.2.0`
- [Fridge simulator](https://hub.docker.com/r/mikazemimi/stall-fridgesim): `mikazemimi/stall-fridgesim:1.0.0`
- [Delivery simulator](https://hub.docker.com/r/mikazemimi/stall-deliverysim): `mikazemimi/stall-deliverysim:1.0.0`
- MQTT broker: `eclipse-mosquitto:2`

Web image `1.0.0` is the initial release, `1.1.0` demonstrates a banner-colour update, and `1.2.0` adds MQTT integration. The Compose deployment uses `1.2.0`.

## Running Locally

### Prerequisites

- Docker Desktop with Docker Compose v2
- PowerShell on Windows (commands below)
- A local copy of this repository

### 1. Configure environment variables

From the repository root, copy the example configuration:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set:

```dotenv
DOCKERHUB_USER=mikazemimi
STALL_NAME=Syahmi Vendor Stall - 52224224168
MQTT_USER=stall
MQTT_PASS=YOUR_PRIVATE_MQTT_PASSWORD
```

Use a new, strong MQTT password. Never commit `.env`.

### 2. Create the broker password file

The broker configuration expects `/mosquitto/config/passwd` inside the container. Generate the corresponding local file using Mosquitto's password utility:

```powershell
docker run --rm -it -v "${PWD}/mosquitto:/mosquitto/config" --entrypoint mosquitto_passwd eclipse-mosquitto:2 -c /mosquitto/config/passwd stall
```

Enter **the same password** as `MQTT_PASS` in `.env`. The file is bind-mounted into the broker, not baked into an image. On some Windows/Docker Desktop setups, the generated file may be readable only by root; the broker runs as a non-root user. If the logs report `Unable to open pwfile`, check file ownership and permissions. For this lab, readable mode `0644` is permitted by the assignment.

### 3. Start the stack

```powershell
docker compose config --quiet
docker compose up -d
docker compose ps
```

The Compose file expects the published images listed above. Confirm that the broker is healthy and all four services are running.

### 4. Open the application

- Order Online: http://localhost:8080/
- Fridge Monitor: http://localhost:8080/fridge
- Delivery Tracking: http://localhost:8080/delivery
- Health endpoint: http://localhost:8080/health

Place a **fictional test order** and refresh the page to see delivery updates. The fridge page displays simulated readings and alerts; refresh it to see the latest values.

### 5. Inspect logs and stop safely

```powershell
docker compose logs --tail 20 web fridge-sim
docker compose down
```

Do **not** add `-v` if you want to preserve SQLite orders and broker data stored in named volumes.

## MQTT Topics

| Topic | Purpose |
|---|---|
| `stall/orders/new` | New order published by the web application |
| `stall/orders/<order-id>/status` | Delivery progress published by the delivery simulator |
| `stall/fridge/fridge-01/telemetry` | Simulated fridge readings |
| `stall/fridge/fridge-01/alert` | High-temperature alerts |

Fridge settings can be adjusted using environment variables such as `BASE_TEMP_C`, `PUBLISH_INTERVAL_S`, `ALERT_THRESHOLD_C`, `FRIDGE_ID`, and `TOPIC_PREFIX` without rebuilding the image.

## Google Sites Demonstration

The customer-facing Google Site contains five pages: **Home**, **Menu**, **Order Online**, **Fridge Monitor**, and **Delivery Tracking**. The last three embed the Flask application using an HTTPS tunnel.

For a temporary demonstration tunnel:

```powershell
cloudflared tunnel --url http://localhost:8080
```

Update the Google Sites embeds if the temporary tunnel URL changes. The laptop, Docker Compose stack, and tunnel must remain running for live embeds to work. The published Google Sites address is recorded in `links.txt`.

**Security:** The tunnel exposes a demonstration application. Use only fictional test orders and addresses. Do not expose real customer data or credentials.

## Assignment Coverage

1. **Task 1:** Dockerise the Flask ordering application and demonstrate build caching, health checks, and image size.
2. **Task 2:** Publish versioned Docker Hub images and verify pull and digest information.
3. **Task 3:** Secure Mosquitto, publish fridge telemetry and alerts, test a second broker, and publish simulator images.
4. **Task 4:** Deploy four services with Docker Compose; demonstrate end-to-end ordering and volume persistence.
5. **Task 5:** Publish a Google Site with three live embedded application pages.
6. **Task 6:** Diagnose four intentionally introduced Compose faults and answer Docker concepts questions.

### Troubleshooting demonstration

The `broken/` folder is for an independently created practice deployment illustrating:

1. Incorrect `MQTT_HOSTNAME` instead of `MQTT_HOST`
2. Fridge simulator isolated on the wrong Docker network
3. Web and broker competing for host port `1883`
4. SQLite volume mounted at `/date` instead of `/data`

Use a separate Compose project/network for troubleshooting. Do not run the broken deployment alongside the normal deployment on the same published ports.

## Notes

- This is an academic demonstration, not a production-ready ordering service.
- The refrigerator and delivery processes are **simulated**, not connected to physical equipment or a delivery provider.
- The `.env` files and broker password file must remain private.
- Docker Hub tags and the public tunnel URL are independent; publishing an image does not host the running Flask application.

## Author

**Syahmi Bin Muhammad Shamsul**  
Bachelor of Information Technology in Internet of Things (Hons)  
Universiti Kuala Lumpur, MIIT  
Student ID: **52224224168**
