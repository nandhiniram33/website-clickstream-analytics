
from kafka import KafkaConsumer
import json
import sys
import os

sys.path.append(os.path.dirname(__file__))
from config import KAFKA_TOPIC, KAFKA_SERVER

# Connect to Kafka
consumer = KafkaConsumer(
    KAFKA_TOPIC,
    bootstrap_servers=KAFKA_SERVER,
    group_id="sweet-shop-console-consumer",
    auto_offset_reset="earliest",
    value_deserializer=lambda x: json.loads(x.decode("utf-8"))
)

# Analytics counters
page_views = 0
product_views = 0
purchases = 0
add_to_cart = 0
confirmed_orders = 0
unique_users = set()

print("Clickstream Analytics Started...")
print("Waiting for website events...\n")

# Read events continuously
for message in consumer:
    event_data = message.value

    if not isinstance(event_data, dict):
        print("Rejected message: payload is not a JSON object")
        continue

    user_id = str(event_data.get("user_id", "")).strip()
    event_type = event_data.get("event")
    if not user_id or event_type not in {
        "page_view", "product_view", "add_to_cart", "remove_from_cart",
        "search", "category_filter", "checkout_started",
        "payment_method_selected", "purchase", "order_confirmed",
    }:
        print("Rejected message: missing user ID or invalid event type")
        continue

    unique_users.add(user_id)

    if event_type == "page_view":
        page_views += 1
    elif event_type == "product_view":
        product_views += 1
    elif event_type == "purchase":
        purchases += 1
    elif event_type == "add_to_cart":
        add_to_cart += 1
    elif event_type == "order_confirmed":
        confirmed_orders += 1

    print("----- Analytics Dashboard -----")
    print("Total Page Views:", page_views)
    print("Total Product Views:", product_views)
    print("Total Add-to-Cart Events:", add_to_cart)
    print("Total Purchases:", purchases)
    print("Confirmed Demo Orders:", confirmed_orders)
    print("Unique Users:", len(unique_users))
    print("--------------------------------\n")
