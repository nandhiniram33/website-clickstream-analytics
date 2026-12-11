
from kafka import KafkaConsumer
import mysql.connector
import json
import uuid
from config import MYSQL_CONFIG, KAFKA_TOPIC, KAFKA_SERVER

# Connect to MySQL
db = mysql.connector.connect(**MYSQL_CONFIG)
cursor = db.cursor()

print("MySQL Connected Successfully!")

# Connect to Kafka
consumer = KafkaConsumer(
    KAFKA_TOPIC,
    bootstrap_servers=KAFKA_SERVER,
    group_id=f"analytics-worker-{uuid.uuid4()}",
    auto_offset_reset="earliest",
    value_deserializer=lambda x: json.loads(x.decode("utf-8"))
)

analytics = {
    "page_views": 0,
    "product_views": 0,
    "purchases": 0,
    "unique_users": []
}

print("Clickstream Analytics Worker Started!")
print("Waiting for website events...\n")

for message in consumer:
    event = message.value

    user_id = event["user_id"]
    event_type = event["event"]
    page = event.get("page")
    product = event.get("product")

    # Store event in MySQL
    sql = """
        INSERT INTO website_events (user_id, event, page, product)
        VALUES (%s, %s, %s, %s)
    """

    cursor.execute(sql, (user_id, event_type, page, product))
    db.commit()

    # Update analytics
    if user_id not in analytics["unique_users"]:
        analytics["unique_users"].append(user_id)

    if event_type == "page_view":
        analytics["page_views"] += 1
    elif event_type == "product_view":
        analytics["product_views"] += 1
    elif event_type == "purchase":
        analytics["purchases"] += 1

    # Save analytics to JSON
    with open("analytics.json", "w") as file:
        json.dump(analytics, file, indent=4)

    print("MySQL: Event Saved!")
    print("Analytics Updated:", analytics)
