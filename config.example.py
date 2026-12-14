import os

MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "your_mysql_username"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "clickstream_db"),
}

KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "website-events")
KAFKA_SERVER = os.getenv("KAFKA_SERVER", "localhost:9092")