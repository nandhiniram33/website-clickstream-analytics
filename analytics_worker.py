
from kafka import KafkaConsumer
import mysql.connector
import json
from config import MYSQL_CONFIG, KAFKA_TOPIC, KAFKA_SERVER

VALID_EVENTS = {
    "page_view", "product_view", "add_to_cart", "remove_from_cart",
    "search", "category_filter", "checkout_started",
    "payment_method_selected", "purchase", "order_confirmed",
}

db = mysql.connector.connect(**MYSQL_CONFIG)
cursor = db.cursor()

print("MySQL Connected Successfully!")

consumer = KafkaConsumer(
    KAFKA_TOPIC,
    bootstrap_servers=KAFKA_SERVER,
    group_id="analytics-worker-sweet-shop",
    auto_offset_reset="earliest",
    enable_auto_commit=False,
    value_deserializer=lambda x: json.loads(x.decode("utf-8")),
)

analytics = {
    "page_views": 0,
    "product_views": 0,
    "add_to_cart": 0,
    "purchases": 0,
    "confirmed_orders": 0,
    "unique_users": [],
}

print("Sweet Shop Analytics Worker Started!")
print("Waiting for website events...\n")

for message in consumer:
    event = message.value
    if not isinstance(event, dict):
        print("Rejected Kafka message: payload is not a JSON object")
        consumer.commit()
        continue

    user_id = str(event.get("user_id", "")).strip()
    event_type = event.get("event")
    page = event.get("page")
    product = event.get("product")
    price = event.get("price")
    quantity = event.get("quantity", 1)
    order_id = event.get("order_id")
    search_term = event.get("search_term")
    category = event.get("category")
    payment_method = event.get("payment_method")

    if not user_id or event_type not in VALID_EVENTS:
        print("Rejected Kafka message: missing user ID or invalid event type")
        consumer.commit()
        continue

    try:
        price = float(price) if price is not None else None
    except (TypeError, ValueError):
        price = None

    try:
        quantity = int(quantity)
        if quantity < 1:
            quantity = 1
    except (TypeError, ValueError):
        quantity = 1

    sql = """
        INSERT IGNORE INTO website_events
            (user_id, event, page, product, price, kafka_partition, kafka_offset,
             quantity, order_id, search_term, category, payment_method)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """

    try:
        cursor.execute(
            sql,
            (
                user_id,
                event_type,
                page,
                product,
                price,
                message.partition,
                message.offset,
                quantity,
                order_id,
                search_term,
                category,
                payment_method,
            ),
        )
        db.commit()
    except mysql.connector.Error as error:
        print("MySQL write failed:", error)
        db.rollback()
        db.reconnect(attempts=3, delay=2)
        cursor = db.cursor()
        continue

    if cursor.rowcount == 0:
        consumer.commit()
        print("Duplicate Kafka message skipped.")
        continue

    consumer.commit()

    if user_id not in analytics["unique_users"]:
        analytics["unique_users"].append(user_id)

    if event_type == "page_view":
        analytics["page_views"] += 1
    elif event_type == "product_view":
        analytics["product_views"] += 1
    elif event_type == "add_to_cart":
        analytics["add_to_cart"] += 1
    elif event_type == "purchase":
        analytics["purchases"] += 1
    elif event_type == "order_confirmed":
        analytics["confirmed_orders"] += 1

    with open("analytics.json", "w", encoding="utf-8") as file:
        json.dump(analytics, file, indent=4)

    print("MySQL: Event Saved!")
    print("Analytics Updated:", analytics)
