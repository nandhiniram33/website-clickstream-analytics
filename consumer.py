
from kafka import KafkaConsumer
import json

# Connect to Kafka
consumer = KafkaConsumer(
    "website-events",
    bootstrap_servers="localhost:9092",
    auto_offset_reset="earliest",
    value_deserializer=lambda x: json.loads(x.decode("utf-8"))
)

# Analytics counters
page_views = 0
product_views = 0
purchases = 0
unique_users = set()

print("Clickstream Analytics Started...")
print("Waiting for website events...\n")

# Read events continuously
for message in consumer:
    event_data = message.value

    user_id = event_data["user_id"]
    event_type = event_data["event"]

    unique_users.add(user_id)

    if event_type == "page_view":
        page_views += 1
    elif event_type == "product_view":
        product_views += 1
    elif event_type == "purchase":
        purchases += 1

    print("----- Analytics Dashboard -----")
    print("Total Page Views:", page_views)
    print("Total Product Views:", product_views)
    print("Total Purchases:", purchases)
    print("Unique Users:", len(unique_users))
    print("--------------------------------\n")
