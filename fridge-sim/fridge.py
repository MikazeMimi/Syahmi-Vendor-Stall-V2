import os
import json
import time
import random

import paho.mqtt.client as mqtt


# MQTT configuration
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
MQTT_TLS = os.getenv("MQTT_TLS", "false").lower() == "true"

TOPIC_PREFIX = os.getenv("TOPIC_PREFIX", "stall")
FRIDGE_ID = os.getenv("FRIDGE_ID", "fridge-01")

# Temperature configuration
INTERVAL = float(os.getenv("PUBLISH_INTERVAL_S", "5"))
BASE_TEMP = float(os.getenv("BASE_TEMP_C", "3.5"))
THRESHOLD = float(os.getenv("ALERT_THRESHOLD_C", "5.0"))


# Create MQTT client
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

if MQTT_USER:
    client.username_pw_set(MQTT_USER, MQTT_PASS)

if MQTT_TLS:
    client.tls_set()


# Connect to MQTT broker
while True:
    try:
        client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
        client.loop_start()
        print("Connected to MQTT broker", flush=True)
        break

    except Exception as error:
        print(f"Connection failed: {error}", flush=True)
        time.sleep(3)


# Track consecutive high temperatures
streak = 0


# Publish temperature readings
while True:

    temperature = round(
        BASE_TEMP + random.uniform(-0.4, 0.4),
        2
    )

    payload = {
        "fridgeId": FRIDGE_ID,
        "tempC": temperature,
        "doorOpen": False,
        "ts": int(time.time())
    }

    telemetry_topic = (
        f"{TOPIC_PREFIX}/fridge/{FRIDGE_ID}/telemetry"
    )

    client.publish(
        telemetry_topic,
        json.dumps(payload)
    )

    print(
        f"Published temperature: {temperature}°C",
        flush=True
    )

    # Check temperature threshold
    if temperature > THRESHOLD:
        streak += 1
    else:
        streak = 0

    # Send alert after three consecutive high readings
    if streak >= 3:

        alert_topic = (
            f"{TOPIC_PREFIX}/fridge/{FRIDGE_ID}/alert"
        )

        alert_payload = {
            "fridgeId": FRIDGE_ID,
            "tempC": temperature,
            "message": "Temperature exceeded threshold for 3 readings",
            "ts": int(time.time())
        }

        client.publish(
            alert_topic,
            json.dumps(alert_payload)
        )

        print(
            "WARNING: High temperature alert!",
            flush=True
        )

        streak = 0

    time.sleep(INTERVAL)