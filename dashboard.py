import json
from datetime import datetime

import mysql.connector
import pandas as pd
import streamlit as st

from config import MYSQL_CONFIG
from demo_website.catalog import PRODUCTS
from analytics_reset import mysql_timestamp, reset_date


SWEET_NAMES = {product["name"] for product in PRODUCTS}
SWEET_EVENT_TYPES = {
    "page_view",
    "product_view",
    "add_to_cart",
    "remove_from_cart",
    "search",
    "category_filter",
    "checkout_started",
    "payment_method_selected",
    "purchase",
    "order_confirmed",
}

st.set_page_config(
    page_title="Sweet Paradise Analytics",
    page_icon="\U0001f36c",
    layout="wide",
)

st.markdown(
    """
    <style>
    [data-testid="stMetricLabel"] p {
        white-space: normal;
        overflow: visible;
        line-height: 1.25;
        min-height: 2.5em;
    }
    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"] {
        color: inherit;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Sweet Paradise Analytics")
st.caption("Real-time Kafka activity and scheduled Airflow summaries")
st.caption(f"Sweet Paradise analytics start: {mysql_timestamp()} (events before this time are excluded)")


def sweet_product_frame(rows, product_column, count_column):
    if not rows:
        return pd.DataFrame(columns=[product_column, count_column])

    frame = pd.DataFrame(rows)
    frame = frame[
        frame[product_column].isin(SWEET_NAMES)
    ]
    if frame.empty:
        return pd.DataFrame(columns=[product_column, count_column])

    frame = frame.sort_values(count_column, ascending=False)
    frame[product_column] = frame[product_column].astype(str)
    return frame


def sweet_name_placeholders():
    return ",".join(["%s"] * len(SWEET_NAMES))


def parse_json_object(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def sweet_json_counts(value):
    data = parse_json_object(value)
    filtered = {
        str(name): int(count)
        for name, count in data.items()
        if name in SWEET_NAMES
    }
    return dict(sorted(filtered.items(), key=lambda item: item[1], reverse=True))


def is_sweet_event(row):
    event = row.get("event")
    if event not in SWEET_EVENT_TYPES:
        return False

    if event == "page_view":
        return row.get("page") == "home"

    product = row.get("product")
    if event in {"product_view", "add_to_cart", "remove_from_cart", "purchase"}:
        return product in SWEET_NAMES

    return True


@st.fragment(run_every="2s")
def show_real_time():
    db = None
    cursor = None
    try:
        db = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = db.cursor(dictionary=True)
        placeholders = sweet_name_placeholders()
        names = tuple(sorted(SWEET_NAMES))
        reset_timestamp = mysql_timestamp()

        cursor.execute(
            f"""
            SELECT
                COUNT(CASE WHEN event = 'page_view' AND page = 'home' AND event_time >= %s THEN 1 END) AS page_views,
                COUNT(CASE WHEN event = 'product_view' AND product IN ({placeholders}) AND event_time >= %s THEN 1 END) AS product_views,
                COUNT(CASE WHEN event = 'add_to_cart' AND product IN ({placeholders}) AND event_time >= %s THEN 1 END) AS add_to_cart,
                COUNT(CASE WHEN event = 'purchase' AND product IN ({placeholders}) AND event_time >= %s THEN 1 END) AS purchases,
                COUNT(CASE WHEN event = 'order_confirmed' AND event_time >= %s THEN 1 END) AS confirmed_orders
            FROM website_events
            """,
            (reset_timestamp,) + names + (reset_timestamp,) + names
            + (reset_timestamp,) + names + (reset_timestamp,)
            + (reset_timestamp,),
        )
        metrics = cursor.fetchone() or {
            "page_views": 0,
            "product_views": 0,
            "add_to_cart": 0,
            "purchases": 0,
            "confirmed_orders": 0,
        }

        cursor.execute(
            f"""
            SELECT COUNT(DISTINCT user_id) AS unique_users
            FROM website_events
            WHERE event_time >= %s
              AND (
                (event = 'page_view' AND page = 'home')
                OR (event = 'product_view' AND product IN ({placeholders}))
                OR (event = 'add_to_cart' AND product IN ({placeholders}))
                OR (event = 'remove_from_cart' AND product IN ({placeholders}))
                OR (event = 'purchase' AND product IN ({placeholders}))
                OR event = 'order_confirmed'
              )
            """,
            (reset_timestamp,) + names + names + names + names,
        )
        unique_row = cursor.fetchone() or {"unique_users": 0}
        metrics["unique_users"] = unique_row["unique_users"]

        cursor.execute(
            f"""
            SELECT product, COUNT(*) AS total_views
            FROM website_events
            WHERE event = 'product_view'
              AND product IN ({placeholders})
              AND event_time >= %s
            GROUP BY product
            ORDER BY total_views DESC
            """,
            names + (reset_timestamp,),
        )
        product_views = sweet_product_frame(
            cursor.fetchall(),
            "product",
            "total_views",
        )

        cursor.execute(
            f"""
            SELECT product, COUNT(*) AS total_purchases
            FROM website_events
            WHERE event = 'purchase'
              AND product IN ({placeholders})
              AND event_time >= %s
            GROUP BY product
            ORDER BY total_purchases DESC
            """,
            names + (reset_timestamp,),
        )
        product_purchases = sweet_product_frame(
            cursor.fetchall(),
            "product",
            "total_purchases",
        )

        cursor.execute(
            """
            SELECT user_id, event, page, product, price, quantity, order_id,
                   search_term, category, payment_method, event_time
            FROM website_events
            WHERE event IN (
                'page_view','product_view','add_to_cart','remove_from_cart',
                'search','category_filter','checkout_started',
                'payment_method_selected','purchase','order_confirmed'
            )
              AND event_time >= %s
            ORDER BY id DESC
            LIMIT 100
            """,
            (reset_timestamp,),
        )
        raw_events = cursor.fetchall()
        filtered_events = [row for row in raw_events if is_sweet_event(row)]
        events = pd.DataFrame(filtered_events).head(20) if filtered_events else pd.DataFrame(
            columns=[
                "user_id", "event", "page", "product", "price", "quantity",
                "order_id", "search_term", "category", "payment_method", "event_time",
            ]
        )

        cursor.close()
        db.close()
        cursor = None
        db = None

        st.header("A. Real-Time Sweet Paradise Analytics")
        st.caption("Read from `website_events` | Electronics records are excluded by the Sweet catalog allow-list")
        status_columns = st.columns([3, 1])
        status_columns[0].caption(
            f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        status_columns[1].caption("Auto Refresh: 2 seconds")

        conversion_rate = (
            metrics["purchases"] / metrics["product_views"] * 100
            if metrics["product_views"] > 0
            else 0.0
        )

        top_row = st.columns(4)
        top_row[0].metric("Page Views", metrics["page_views"])
        top_row[1].metric("Product Views", metrics["product_views"])
        top_row[2].metric("Add to Cart", metrics["add_to_cart"])
        top_row[3].metric("Purchases", metrics["purchases"])

        bottom_row = st.columns(3)
        bottom_row[0].metric("Confirmed Demo Orders", metrics["confirmed_orders"])
        bottom_row[1].metric("Unique Users", metrics["unique_users"])
        bottom_row[2].metric("Demo Conversion", f"{conversion_rate:.2f}%")

        activity = pd.DataFrame(
            {
                "Activity": [
                    "Page Views",
                    "Product Views",
                    "Add to Cart",
                    "Purchases",
                    "Confirmed Orders",
                ],
                "Count": [
                    metrics["page_views"],
                    metrics["product_views"],
                    metrics["add_to_cart"],
                    metrics["purchases"],
                    metrics["confirmed_orders"],
                ],
            }
        )
        st.subheader("Sweet Paradise Daily Activity")
        st.bar_chart(activity, x="Activity", y="Count")

        left, right = st.columns(2)
        with left:
            st.subheader("Product-wise Views")
            if not product_views.empty:
                st.bar_chart(product_views, x="product", y="total_views")
                st.dataframe(product_views, use_container_width=True, hide_index=True)
            else:
                st.info("No Sweet Paradise product views are available yet.")

        with right:
            st.subheader("Product-wise Purchases")
            if not product_purchases.empty:
                st.bar_chart(product_purchases, x="product", y="total_purchases")
                st.dataframe(product_purchases, use_container_width=True, hide_index=True)
            else:
                st.info("No Sweet Paradise purchase events are available yet.")

        st.subheader("Recent Sweet Paradise Events")
        st.dataframe(events, use_container_width=True, hide_index=True)

    except mysql.connector.Error as error:
        st.error(f"MySQL real-time analytics error: {error}")
    finally:
        if cursor is not None:
            cursor.close()
        if db is not None and db.is_connected():
            db.close()


def show_batch():
    st.header("B. Airflow Batch Analytics")
    st.caption("Scheduled Sweet Paradise summaries from `sweet_shop_daily_summary`")

    try:
        db = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT *
            FROM sweet_shop_daily_summary
            WHERE summary_date >= %s
            ORDER BY summary_date DESC
            LIMIT 30
            """,
            (reset_date(),),
        )
        summaries = cursor.fetchall()
        cursor.close()
        db.close()

        if not summaries:
            st.info(
                "No Airflow batch summary exists yet. "
                "Trigger `sweet_shop_analytics_pipeline` to create one."
            )
            return

        latest = summaries[0]
        latest_popular = latest.get("most_popular_sweet")
        if latest_popular not in SWEET_NAMES:
            latest_popular = None

        batch_top = st.columns(3)
        batch_top[0].metric(
            "Latest Purchase Value",
            f"₹{float(latest['total_purchase_value']):,.2f}",
        )
        batch_top[1].metric("Most Popular Sweet", latest_popular or "N/A")
        batch_top[2].metric("Latest Purchases", latest["purchase_count"])

        batch_bottom = st.columns(3)
        batch_bottom[0].metric("Daily Add to Cart", latest["add_to_cart_count"])
        batch_bottom[1].metric("Confirmed Orders", latest.get("confirmed_orders", 0))
        batch_bottom[2].metric("Latest Unique Users", latest["unique_users"])

        df = pd.DataFrame(summaries)
        df["summary_date"] = pd.to_datetime(df["summary_date"])
        df = df.sort_values("summary_date")

        st.subheader("Daily Batch Metrics")
        st.dataframe(
            df[
                [
                    "summary_date",
                    "page_views",
                    "product_views",
                    "add_to_cart_count",
                    "purchase_count",
                    "unique_users",
                    "total_purchase_value",
                    "confirmed_orders",
                    "confirmed_order_value",
                    "most_popular_sweet",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        st.subheader("Product-wise Batch Performance")
        view_counts = sweet_json_counts(latest.get("product_views_json"))
        purchase_counts = sweet_json_counts(latest.get("product_purchases_json"))

        performance_left, performance_right = st.columns(2)
        with performance_left:
            st.markdown("**Sweet-wise Views**")
            if view_counts:
                view_frame = pd.DataFrame(
                    {"Sweet": list(view_counts), "Views": list(view_counts.values())}
                )
                st.bar_chart(view_frame, x="Sweet", y="Views")
                st.dataframe(view_frame, use_container_width=True, hide_index=True)
            else:
                st.info("No Sweet Paradise product-view batch data is available.")

        with performance_right:
            st.markdown("**Sweet-wise Purchases**")
            if purchase_counts:
                purchase_frame = pd.DataFrame(
                    {"Sweet": list(purchase_counts), "Purchases": list(purchase_counts.values())}
                )
                st.bar_chart(purchase_frame, x="Sweet", y="Purchases")
                st.dataframe(purchase_frame, use_container_width=True, hide_index=True)
            else:
                st.info("No Sweet Paradise purchase batch data is available.")

        st.subheader("Historical Trend")
        chart = df.set_index("summary_date")[
            [
                "page_views",
                "product_views",
                "add_to_cart_count",
                "purchase_count",
                "confirmed_orders",
                "unique_users",
            ]
        ]
        st.line_chart(chart)

    except mysql.connector.Error as error:
        st.error(f"MySQL batch analytics error: {error}")


show_real_time()
show_batch()
