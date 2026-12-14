import os
import sys

import mysql.connector

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import MYSQL_CONFIG


def column_exists(cursor, table, column):
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.columns
        WHERE table_schema = %s AND table_name = %s AND column_name = %s
        """,
        (MYSQL_CONFIG["database"], table, column),
    )
    return cursor.fetchone()[0] > 0


def ensure_column(cursor, table, column, definition):
    if not column_exists(cursor, table, column):
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def migrate():
    db = mysql.connector.connect(**MYSQL_CONFIG)
    cursor = db.cursor()
    ensure_column(cursor, "website_events", "price", "DECIMAL(10,2) NULL")
    ensure_column(cursor, "website_events", "kafka_partition", "INT NULL")
    ensure_column(cursor, "website_events", "kafka_offset", "BIGINT NULL")
    ensure_column(cursor, "website_events", "quantity", "INT NULL")
    ensure_column(cursor, "website_events", "order_id", "VARCHAR(80) NULL")
    ensure_column(cursor, "website_events", "search_term", "VARCHAR(100) NULL")
    ensure_column(cursor, "website_events", "category", "VARCHAR(100) NULL")
    ensure_column(cursor, "website_events", "payment_method", "VARCHAR(50) NULL")

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.statistics
        WHERE table_schema = %s
          AND table_name = 'website_events'
          AND index_name = 'uq_kafka_message'
        """,
        (MYSQL_CONFIG["database"],),
    )
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "CREATE UNIQUE INDEX uq_kafka_message "
            "ON website_events (kafka_partition, kafka_offset)"
        )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sweet_shop_daily_summary (
            summary_date DATE PRIMARY KEY,
            page_views INT NOT NULL DEFAULT 0,
            product_views INT NOT NULL DEFAULT 0,
            add_to_cart_count INT NOT NULL DEFAULT 0,
            purchase_count INT NOT NULL DEFAULT 0,
            unique_users INT NOT NULL DEFAULT 0,
            total_purchase_value DECIMAL(12,2) NOT NULL DEFAULT 0,
            most_popular_sweet VARCHAR(100) NULL,
            updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                ON UPDATE CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS sweet_shop_rejected_events (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            raw_event_id INT NULL,
            rejection_reason VARCHAR(255) NOT NULL,
            rejected_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    ensure_column(cursor, "sweet_shop_daily_summary", "product_views_json", "JSON NULL")
    ensure_column(cursor, "sweet_shop_daily_summary", "product_purchases_json", "JSON NULL")
    ensure_column(cursor, "sweet_shop_daily_summary", "daily_sales_json", "JSON NULL")
    ensure_column(cursor, "sweet_shop_daily_summary", "conversion_percentage", "DECIMAL(8,2) NOT NULL DEFAULT 0")
    ensure_column(cursor, "sweet_shop_daily_summary", "rejected_record_count", "INT NOT NULL DEFAULT 0")
    ensure_column(cursor, "sweet_shop_daily_summary", "confirmed_orders", "INT NOT NULL DEFAULT 0")
    ensure_column(cursor, "sweet_shop_daily_summary", "confirmed_order_value", "DECIMAL(12,2) NOT NULL DEFAULT 0")
    db.commit()
    cursor.close()
    db.close()
    print("Database migration completed.")


if __name__ == "__main__":
    migrate()
