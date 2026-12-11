
import streamlit as st
import pandas as pd
import mysql.connector
from config import MYSQL_CONFIG

st.set_page_config(
    page_title="Clickstream Analytics",
    layout="wide"
)

st.title("Website Clickstream Analytics")
st.write("Real-Time Website Activity Dashboard")


@st.fragment(run_every="2s")
def show_dashboard():

    try:
        db = mysql.connector.connect(**MYSQL_CONFIG)
        cursor = db.cursor(dictionary=True)

        # Get overall analytics
        cursor.execute("""
            SELECT
                COUNT(CASE WHEN event = 'page_view' THEN 1 END) AS page_views,
                COUNT(CASE WHEN event = 'product_view' THEN 1 END) AS product_views,
                COUNT(CASE WHEN event = 'purchase' THEN 1 END) AS purchases,
                COUNT(DISTINCT user_id) AS unique_users
            FROM website_events
        """)

        data = cursor.fetchone()

        # Get product-wise views
        cursor.execute("""
            SELECT product, COUNT(*) AS total_views
            FROM website_events
            WHERE event = 'product_view'
            GROUP BY product
            ORDER BY total_views DESC
        """)

        product_views = cursor.fetchall()

        # Get recent website events
        cursor.execute("""
            SELECT user_id, event, page, product, event_time
            FROM website_events
            ORDER BY id DESC
            LIMIT 10
        """)

        events = cursor.fetchall()

        cursor.close()
        db.close()

        # Calculate purchase conversion rate
        conversion_rate = (
            data["purchases"] / data["product_views"] * 100
            if data["product_views"] > 0
            else 0
        )

        # Display five analytics metrics
        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric("Page Views", data["page_views"])
        col2.metric("Product Views", data["product_views"])
        col3.metric("Purchases", data["purchases"])
        col4.metric("Unique Users", data["unique_users"])
        col5.metric("Conversion Rate", f"{conversion_rate:.2f}%")

        # Website activity chart
        st.subheader("Website Activity Overview")

        chart_data = pd.DataFrame({
            "Event": ["Page Views", "Product Views", "Purchases"],
            "Count": [
                data["page_views"],
                data["product_views"],
                data["purchases"]
            ]
        })

        st.bar_chart(chart_data, x="Event", y="Count")

        # Most viewed products
        st.subheader("Most Viewed Products")

        if product_views:
            product_df = pd.DataFrame(product_views)
            st.bar_chart(
                product_df,
                x="product",
                y="total_views"
            )
        else:
            st.write("No product views available yet.")

        # Recent website events
        st.subheader("Recent Website Events")

        st.dataframe(
            pd.DataFrame(events),
            use_container_width=True
        )

    except mysql.connector.Error as error:
        st.error(f"MySQL Error: {error}")


show_dashboard()
