import json
import os
import sys
from collections import Counter
from datetime import date, datetime

import mysql.connector

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import MYSQL_CONFIG
from analytics_reset import get_reset_timestamp

VALID_EVENTS = {
    "page_view", "product_view", "add_to_cart", "remove_from_cart",
    "search", "category_filter", "checkout_started",
    "payment_method_selected", "purchase", "order_confirmed",
}
VALID_PRODUCTS = {
    "Gulab Jamun": 120,
    "Mysore Pak": 180,
    "Kaju Katli": 350,
    "Laddu": 150,
    "Jangiri": 130,
    "Milk Peda": 200,
    "Rasgulla": 160,
    "Rasmalai": 220,
    "Badusha": 140,
    "Soan Papdi": 190,
    "Adhirasam": 170,
    "Coconut Burfi": 160,
    "Motichoor Laddu": 210,
    "Kalakand": 240,
    "Palkova": 230,
    "Kesar Peda": 260,
    "Dharwad Peda": 250,
    "Bombay Halwa": 180,
    "Karachi Halwa": 200,
    "Dry Fruit Laddu": 320,
    "Besan Laddu": 170,
    "Jalebi": 140,
    "Malai Sandwich": 280,
    "Anjeer Roll": 340,
    "Dates Halwa": 300,
    "Wheat Halwa": 190,
    "Cashew Burfi": 330,
    "Peanut Chikki": 110,
    "Tirunelveli Halwa": 230,
    "Kozhukattai": 150,
}


def connect():
    return mysql.connector.connect(**MYSQL_CONFIG)


def extract_events(start_date=None, end_date=None, **_):
    from datetime import datetime, time, timedelta

    db = connect()
    cursor = db.cursor(dictionary=True)

    if isinstance(start_date, datetime):
        interval_start = start_date
    else:
        interval_start = datetime.combine(start_date or date.today(), time.min)
    if isinstance(end_date, datetime):
        interval_end = end_date
    else:
        interval_end = datetime.combine(
            end_date or (interval_start.date() + timedelta(days=1)),
            time.min,
        )

    reset_timestamp = get_reset_timestamp()
    if reset_timestamp.tzinfo is not None:
        reset_timestamp = reset_timestamp.astimezone().replace(tzinfo=None)

    if reset_timestamp > interval_start:
        interval_start = reset_timestamp
    if interval_end <= interval_start:
        interval_end = interval_start

    cursor.execute(
        """
        SELECT id, user_id, event, page, product, price, event_time,
               quantity, order_id, search_term, category, payment_method
        FROM website_events
        WHERE event_time >= %s AND event_time < %s
        ORDER BY event_time, id
        """,
        (interval_start, interval_end),
    )
    records = cursor.fetchall()
    cursor.close()
    db.close()

    serialized = []
    for record in records:
        record["event_time"] = (
            record["event_time"].isoformat()
            if hasattr(record["event_time"], "isoformat")
            else str(record["event_time"])
        )
        serialized.append(record)
    return {
        "records": serialized,
        "extracted_count": len(serialized),
        "start_date": str(start_date),
        "end_date": str(end_date),
    }


def validate_events(extracted, **_):
    valid = []
    invalid = []
    for record in extracted.get("records", []):
        reasons = []
        if not str(record.get("user_id") or "").strip():
            reasons.append("missing_user_id")
        event_type = record.get("event")
        if not event_type:
            reasons.append("missing_event_type")
        elif event_type not in VALID_EVENTS:
            reasons.append("invalid_event_type")
        if not record.get("event_time"):
            reasons.append("missing_timestamp")

        product = record.get("product")
        if event_type in {"product_view", "add_to_cart", "purchase"}:
            if product not in VALID_PRODUCTS:
                reasons.append("invalid_product_name")
            try:
                price = float(record.get("price"))
                if price <= 0:
                    reasons.append("invalid_price")
            except (TypeError, ValueError):
                reasons.append("invalid_price")

        if reasons:
            invalid.append({
                "raw_event_id": record.get("id"),
                "record": record,
                "reasons": ";".join(reasons),
            })
        else:
            valid.append(record)
    return {
        "valid": valid,
        "invalid": invalid,
        "valid_count": len(valid),
        "invalid_count": len(invalid),
        "extracted_count": extracted.get("extracted_count", 0),
    }


def clean_events(validated, **_):
    seen = set()
    cleaned = []
    duplicate_count = 0
    for record in validated.get("valid", []):
        key = (
            record.get("user_id"),
            record.get("event"),
            record.get("page"),
            record.get("product"),
            str(record.get("price")),
            record.get("event_time"),
        )
        if key in seen:
            duplicate_count += 1
            continue
        seen.add(key)
        cleaned.append(record)

    db = connect()
    cursor = db.cursor()
    for rejected in validated.get("invalid", []):
        cursor.execute(
            """
            INSERT INTO sweet_shop_rejected_events
                (raw_event_id, rejection_reason)
            VALUES (%s, %s)
            """,
            (rejected["raw_event_id"], rejected["reasons"]),
        )
    db.commit()
    cursor.close()
    db.close()

    return {
        "cleaned": cleaned,
        "cleaned_count": len(cleaned),
        "duplicate_count": duplicate_count,
        "rejected_count": validated.get("invalid_count", 0),
    }


def generate_daily_summary(cleaned, extracted, **_):
    records = cleaned.get("cleaned", [])
    page_views = sum(r["event"] == "page_view" for r in records)
    product_views = sum(r["event"] == "product_view" for r in records)
    add_to_cart = sum(r["event"] == "add_to_cart" for r in records)
    purchases = sum(r["event"] == "purchase" for r in records)
    confirmed_order_ids = {
        r["order_id"] for r in records
        if r["event"] == "order_confirmed" and r.get("order_id")
    }
    confirmed_orders = len(confirmed_order_ids)
    confirmed_order_value = sum(
        float(r["price"]) * int(r.get("quantity") or 1)
        for r in records
        if r["event"] == "purchase"
        and r.get("order_id") in confirmed_order_ids
        and r.get("price") is not None
    )
    unique_users = len({r["user_id"] for r in records if r.get("user_id")})

    product_view_counts = Counter(
        r["product"] for r in records
        if r["event"] == "product_view" and r.get("product")
    )
    product_purchase_counts = Counter(
        r["product"] for r in records
        if r["event"] == "purchase" and r.get("product")
    )
    purchase_value = sum(
        float(r["price"]) for r in records
        if r["event"] == "purchase" and r.get("price") is not None
    )
    most_popular = (
        product_view_counts.most_common(1)[0][0]
        if product_view_counts
        else None
    )
    conversion = (purchases / product_views * 100) if product_views else 0.0

    start_text = extracted.get("start_date")
    summary_date = str(start_text)[:10] if start_text else date.today().isoformat()

    return {
        "summary_date": summary_date,
        "page_views": page_views,
        "product_views": product_views,
        "add_to_cart_count": add_to_cart,
        "purchase_count": purchases,
        "unique_users": unique_users,
        "total_purchase_value": round(purchase_value, 2),
        "most_popular_sweet": most_popular,
        "product_views_json": dict(product_view_counts),
        "product_purchases_json": dict(product_purchase_counts),
        "daily_sales_json": {"purchase_count": purchases, "total_purchase_value": round(purchase_value, 2)},
        "conversion_percentage": round(conversion, 2),
        "rejected_record_count": cleaned.get("rejected_count", 0),
        "confirmed_orders": confirmed_orders,
        "confirmed_order_value": round(confirmed_order_value, 2),
    }


def store_daily_summary(summary, **_):
    db = connect()
    cursor = db.cursor()
    cursor.execute(
        """
        INSERT INTO sweet_shop_daily_summary (
            summary_date, page_views, product_views, add_to_cart_count,
            purchase_count, unique_users, total_purchase_value, most_popular_sweet,
            product_views_json, product_purchases_json, daily_sales_json,
            conversion_percentage, rejected_record_count,
            confirmed_orders, confirmed_order_value
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s, %s,
            CAST(%s AS JSON), CAST(%s AS JSON), CAST(%s AS JSON), %s, %s, %s, %s
        )
        ON DUPLICATE KEY UPDATE
            page_views = VALUES(page_views),
            product_views = VALUES(product_views),
            add_to_cart_count = VALUES(add_to_cart_count),
            purchase_count = VALUES(purchase_count),
            unique_users = VALUES(unique_users),
            total_purchase_value = VALUES(total_purchase_value),
            most_popular_sweet = VALUES(most_popular_sweet),
            product_views_json = VALUES(product_views_json),
            product_purchases_json = VALUES(product_purchases_json),
            daily_sales_json = VALUES(daily_sales_json),
            conversion_percentage = VALUES(conversion_percentage),
            rejected_record_count = VALUES(rejected_record_count),
            confirmed_orders = VALUES(confirmed_orders),
            confirmed_order_value = VALUES(confirmed_order_value)
        """,
        (
            summary["summary_date"],
            summary["page_views"],
            summary["product_views"],
            summary["add_to_cart_count"],
            summary["purchase_count"],
            summary["unique_users"],
            summary["total_purchase_value"],
            summary["most_popular_sweet"],
            json.dumps(summary["product_views_json"]),
            json.dumps(summary["product_purchases_json"]),
            json.dumps(summary["daily_sales_json"]),
            summary["conversion_percentage"],
            summary["rejected_record_count"],
            summary["confirmed_orders"],
            summary["confirmed_order_value"],
        ),
    )
    db.commit()
    cursor.close()
    db.close()
    return summary


def pipeline_completion(stored, cleaned, extracted, **_):
    print(
        "Sweet Shop pipeline completed.",
        "extracted=", extracted.get("extracted_count", 0),
        "cleaned=", cleaned.get("cleaned_count", 0),
        "duplicates=", cleaned.get("duplicate_count", 0),
        "rejected=", cleaned.get("rejected_count", 0),
        "summary_date=", stored.get("summary_date"),
    )
    return {
        "status": "success",
        "extracted": extracted.get("extracted_count", 0),
        "cleaned": cleaned.get("cleaned_count", 0),
        "duplicates": cleaned.get("duplicate_count", 0),
        "rejected": cleaned.get("rejected_count", 0),
    }
