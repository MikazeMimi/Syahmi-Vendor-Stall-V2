import os
import json
import time
import threading

import paho.mqtt.client as mqtt


# MQTT configuration
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
MQTT_TLS = os.getenv("MQTT_TLS", "false").lower() == "true"

TOPIC_PREFIX = os.getenv("TOPIC_PREFIX", "stall")


# Delivery stages
STAGES = [
    "placed",
    "preparing",
    "out_for_delivery",
    "delivered"
]


# Create MQTT client
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

if MQTT_USER:
    client.username_pw_set(MQTT_USER, MQTT_PASS)

if MQTT_TLS:
    client.tls_set()


# Simulate order delivery
def process_order(order_id):

    for stage in STAGES:

        topic = f"{TOPIC_PREFIX}/orders/{order_id}/status"

        client.publish(
            topic,
            stage,
            retain=True
        )

        print(
            f"Order {order_id}: {stage}",
            flush=True
        )

        time.sleep(15)


# Subscribe when connected
def on_connect(client, userdata, flags, reason_code, properties):

    print("Connected to MQTT broker", flush=True)

    client.subscribe(
        f"{TOPIC_PREFIX}/orders/new"
    )


# Receive new orders
def on_message(client, userdata, message):

    try:
        data = json.loads(
            message.payload.decode("utf-8")
        )

        order_id = data.get("orderId")

        if order_id:

            thread = threading.Thread(
                target=process_order,
                args=(order_id,),
                daemon=True
            )

            thread.start()

    except Exception as error:
        print(
            f"Error processing order: {error}",
            flush=True
        )


client.on_connect = on_connect
client.on_message = on_message


# Connect to broker
while True:

    try:
        client.connect(
            MQTT_HOST,
            MQTT_PORT,
            keepalive=60
        )

        client.loop_forever()

    except Exception as error:

        print(
            f"MQTT connection error: {error}",
            flush=True
        )

        time.sleep(3)