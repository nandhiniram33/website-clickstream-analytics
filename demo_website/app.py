
from flask import Flask, render_template, request, jsonify
from kafka import KafkaProducer
import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import KAFKA_TOPIC, KAFKA_SERVER
from catalog import PRODUCTS, CATEGORIES

app = Flask(__name__)
producer = None


def get_producer():
    global producer
    if producer is None:
        producer = KafkaProducer(
            bootstrap_servers=KAFKA_SERVER,
            value_serializer=lambda x: json.dumps(x).encode("utf-8"),
            acks="all",
            retries=3,
            bootstrap_timeout_ms=3000,
        )
    return producer

VALID_EVENTS = {
    "page_view", "product_view", "add_to_cart", "remove_from_cart",
    "search", "category_filter", "checkout_started",
    "payment_method_selected", "purchase", "order_confirmed",
}

@app.route("/")
def home():
    return render_template("index.html", products=PRODUCTS, categories=CATEGORIES)

@app.route("/cart")
@app.route("/checkout")
@app.route("/payment")
@app.route("/confirmation")
@app.route("/orders")
def app_pages():
    return render_template("index.html", products=PRODUCTS, categories=CATEGORIES)

@app.route("/api/products")
def product_api():
    return jsonify({"products": PRODUCTS, "categories": CATEGORIES})

@app.route("/api/products/<product_id>")
def product_detail(product_id):
    product = next((item for item in PRODUCTS if item["id"] == product_id), None)
    if not product:
        return jsonify({"status": "error", "message": "Product not found"}), 404
    related = [
        item for item in PRODUCTS
        if item["category"] == product["category"] and item["id"] != product["id"]
    ][:4]
    return jsonify({"status": "success", "product": product, "related": related})

@app.route("/track", methods=["POST"])
def track_event():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"status": "error", "message": "Invalid JSON event"}), 400

    event_type = data.get("event")
    user_id = str(data.get("user_id", "")).strip()
    if not user_id:
        return jsonify({"status": "error", "message": "A unique user ID is required"}), 400
    if event_type not in VALID_EVENTS:
        return jsonify({"status": "error", "message": "Invalid event type"}), 400

    product = data.get("product")
    product_map = {item["name"]: item["price"] for item in PRODUCTS}
    price = product_map.get(product)
    if price is None:
        try:
            supplied_price = float(data.get("price"))
            price = supplied_price if supplied_price >= 0 else None
        except (TypeError, ValueError):
            price = None
    product_required_events = {
        "product_view", "add_to_cart", "remove_from_cart", "purchase",
    }
    if event_type in product_required_events and (product not in product_map or price is None):
        return jsonify({"status": "error", "message": "Invalid sweet product"}), 400

    quantity = data.get("quantity", 1)
    try:
        quantity = int(quantity)
        if quantity < 1:
            raise ValueError
    except (TypeError, ValueError):
        quantity = 1

    order_id = str(data.get("order_id", "")).strip()[:80] or None

    event = {
        "user_id": user_id,
        "event": event_type,
        "page": data.get("page") or "home",
        "product": product,
        "price": price,
        "quantity": quantity,
        "order_id": order_id,
        "search_term": str(data.get("search_term", "")).strip()[:100] or None,
        "category": str(data.get("category", "")).strip()[:100] or None,
        "payment_method": str(data.get("payment_method", "")).strip()[:50] or None,
    }

    try:
        future = get_producer().send(KAFKA_TOPIC, event)
        future.get(timeout=5)
        return jsonify({"status": "success", "event": event})
    except Exception as error:
        app.logger.error("Kafka event delivery failed: %s", error)
        return jsonify({"status": "error", "message": "Event could not reach Kafka"}), 503

if __name__ == "__main__":
    app.run(debug=True, port=5000)
