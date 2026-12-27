import os
import json
import sqlite3
import time
import threading
import html

from flask import (
    Flask,
    request,
    redirect,
    url_for,
    render_template_string,
    jsonify
)

import paho.mqtt.client as mqtt


# ==================================================
# CONFIGURATION
# ==================================================

app = Flask(__name__)

STALL_NAME = os.getenv(
    "STALL_NAME",
    "Syahmi Vendor Stall - 52224224168"
)

PORT = int(os.getenv("PORT", "8080"))
DB_PATH = os.getenv("DB_PATH", "/data/orders.db")

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
MQTT_TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
TOPIC_PREFIX = os.getenv("TOPIC_PREFIX", "stall")


# ==================================================
# MENU
# ==================================================

MENU = [
    {"id": "nasi_lemak", "name": "Nasi Lemak", "price": 8.00},
    {"id": "mee_goreng", "name": "Mee Goreng", "price": 6.00},
    {"id": "nasi_goreng", "name": "Nasi Goreng", "price": 7.50},
    {"id": "roti_canai", "name": "Roti Canai", "price": 2.00},
    {"id": "ayam_goreng", "name": "Ayam Goreng", "price": 5.00},
    {"id": "maggi_goreng", "name": "Maggi Goreng", "price": 6.50},
    {"id": "teh_tarik", "name": "Teh Tarik", "price": 2.50},
    {"id": "sirap_bandung", "name": "Sirap Bandung", "price": 3.50},
    {"id": "milo_ais", "name": "Milo Ais", "price": 3.00},
    {"id": "kopi_o", "name": "Kopi O", "price": 2.00},
]


# ==================================================
# DATABASE
# ==================================================

def get_db():
    return sqlite3.connect(DB_PATH, timeout=10)


def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)

    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                items TEXT NOT NULL,
                address TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'placed',
                created_at REAL NOT NULL
            )
        """)


init_db()


def update_order_status(order_id, status):
    if status not in (
        "placed",
        "preparing",
        "out_for_delivery",
        "delivered"
    ):
        return

    with get_db() as conn:
        conn.execute(
            "UPDATE orders SET status = ? WHERE order_id = ?",
            (status, order_id)
        )


# ==================================================
# MQTT
# ==================================================

latest_fridge = {}
latest_alerts = []

state_lock = threading.Lock()

mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

if MQTT_USER:
    mqtt_client.username_pw_set(MQTT_USER, MQTT_PASS)

if MQTT_TLS:
    mqtt_client.tls_set()


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code.is_failure:
        print(f"MQTT connection rejected: {reason_code}", flush=True)
        return

    print("Web connected to MQTT broker", flush=True)

    client.subscribe(
        f"{TOPIC_PREFIX}/fridge/+/telemetry"
    )

    client.subscribe(
        f"{TOPIC_PREFIX}/fridge/+/alert"
    )

    client.subscribe(
        f"{TOPIC_PREFIX}/orders/+/status"
    )


def on_message(client, userdata, message):
    topic = message.topic
    payload = message.payload.decode("utf-8", errors="replace")
    parts = topic.split("/")

    if len(parts) != 4:
        return

    if parts[0] != TOPIC_PREFIX:
        return

    if parts[1] == "fridge":

        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            return

        if parts[3] == "telemetry":
            with state_lock:
                latest_fridge[parts[2]] = data

        elif parts[3] == "alert":
            with state_lock:
                latest_alerts.insert(0, data)
                del latest_alerts[20:]

    elif parts[1] == "orders" and parts[3] == "status":
        update_order_status(parts[2], payload.strip())


mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message


def mqtt_worker():
    while True:
        try:
            mqtt_client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            mqtt_client.loop_forever()

        except Exception as error:
            print(f"MQTT connection error: {error}", flush=True)
            time.sleep(3)


threading.Thread(target=mqtt_worker, daemon=True).start()


# ==================================================
# WEBSITE TEMPLATE
# ==================================================

HTML = """
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <title>{{ stall_name }}</title>

    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f6f4;
            margin: 0;
        }

        header {
            background: #1565c0;
            color: white;
            padding: 25px;
            text-align: center;
        }

        nav {
            background: #2d6a4f;
            padding: 15px;
            text-align: center;
        }

        nav a {
            color: white;
            margin: 15px;
            text-decoration: none;
            font-weight: bold;
        }

        .container {
            max-width: 900px;
            margin: 30px auto;
            padding: 20px;
        }

        .card {
            background: white;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 6px #ddd;
        }

        .menu-item {
            padding: 10px;
            border-bottom: 1px solid #ddd;
        }

        button {
            background: #2d6a4f;
            color: white;
            border: none;
            padding: 12px 20px;
            cursor: pointer;
            border-radius: 6px;
        }

        input[type=text] {
            padding: 10px;
            width: 90%;
            margin-top: 10px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th, td {
            border-bottom: 1px solid #ddd;
            padding: 10px;
            text-align: left;
        }

        pre {
            background: #eef2f5;
            padding: 15px;
            border-radius: 8px;
            overflow-x: auto;
        }
    </style>
</head>

<body>

<header>
    <h1>{{ stall_name }}</h1>
    <p>Fresh Food • Fast Delivery</p>
</header>

<nav>
    <a href="/">Order Online</a>
    <a href="/fridge">Fridge Monitor</a>
    <a href="/delivery">Delivery Tracking</a>
</nav>

<div class="container">
    {{ content | safe }}
</div>

</body>
</html>
"""


def render_page(content):
    return render_template_string(
        HTML,
        stall_name=STALL_NAME,
        content=content
    )


# ==================================================
# HEALTH CHECK
# ==================================================

@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# ==================================================
# ORDERING PAGE
# ==================================================

@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        selected = request.form.getlist("items")
        address = request.form.get("address", "").strip()

        if not selected or not address:
            return redirect(url_for("home"))

        valid_items = {
            item["name"] for item in MENU
        }

        selected = [
            item for item in selected if item in valid_items
        ]

        if not selected:
            return redirect(url_for("home"))

        order_id = f"ORD-{time.time_ns()}"

        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO orders
                (order_id, items, address, status, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    json.dumps(selected),
                    address,
                    "placed",
                    time.time()
                )
            )

        message = {
            "orderId": order_id,
            "items": selected,
            "address": address
        }

        mqtt_client.publish(
            f"{TOPIC_PREFIX}/orders/new",
            json.dumps(message),
            qos=1
        )

        return redirect(url_for("home"))

    menu_html = ""

    for item in MENU:
        menu_html += f"""
        <div class="menu-item">
            <label>
                <input type="checkbox"
                       name="items"
                       value="{html.escape(item['name'], quote=True)}">
                {html.escape(item['name'])} - RM {item['price']:.2f}
            </label>
        </div>
        """

    with get_db() as conn:
        orders = conn.execute(
            """
            SELECT order_id, items, address, status
            FROM orders
            ORDER BY created_at DESC
            """
        ).fetchall()

    rows = ""

    for order in orders:
        items = ", ".join(json.loads(order[1]))

        rows += f"""
        <tr>
            <td>{html.escape(order[0])}</td>
            <td>{html.escape(items)}</td>
            <td>{html.escape(order[2])}</td>
            <td>{html.escape(order[3])}</td>
        </tr>
        """

    if not rows:
        rows = "<tr><td colspan='4'>No orders yet.</td></tr>"

    content = f"""
    <div class="card">
        <h2>Place Your Order</h2>

        <form method="POST">

            {menu_html}

            <br>

            <input type="text"
                   name="address"
                   placeholder="Delivery address"
                   required>

            <br><br>

            <button type="submit">
                Submit Order
            </button>

        </form>
    </div>

    <div class="card">
        <h2>Recent Orders</h2>

        <table>
            <tr>
                <th>Order ID</th>
                <th>Items</th>
                <th>Address</th>
                <th>Status</th>
            </tr>

            {rows}

        </table>
    </div>
    """

    return render_page(content)


# ==================================================
# FRIDGE MONITOR
# ==================================================

@app.route("/fridge")
def fridge():

    with state_lock:
        fridge_data = json.dumps(
            latest_fridge,
            indent=2
        )

        alert_data = json.dumps(
            latest_alerts,
            indent=2
        )

    content = f"""
    <div class="card">
        <h2>Live Fridge Temperature</h2>
        <pre>{html.escape(fridge_data)}</pre>
    </div>

    <div class="card">
        <h2>Temperature Alerts</h2>
        <pre>{html.escape(alert_data)}</pre>
    </div>
    """

    return render_page(content)


# ==================================================
# DELIVERY TRACKING
# ==================================================

@app.route("/delivery")
def delivery():

    with get_db() as conn:
        orders = conn.execute(
            """
            SELECT order_id, address, status
            FROM orders
            ORDER BY created_at DESC
            """
        ).fetchall()

    rows = ""

    for order in orders:
        rows += f"""
        <tr>
            <td>{html.escape(order[0])}</td>
            <td>{html.escape(order[1])}</td>
            <td>{html.escape(order[2])}</td>
        </tr>
        """

    if not rows:
        rows = "<tr><td colspan='3'>No deliveries yet.</td></tr>"

    content = f"""
    <div class="card">
        <h2>Delivery Tracking</h2>

        <table>
            <tr>
                <th>Order ID</th>
                <th>Address</th>
                <th>Status</th>
            </tr>

            {rows}

        </table>
    </div>
    """

    return render_page(content)


# ==================================================
# START APPLICATION
# ==================================================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=PORT
    )