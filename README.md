# Website Clickstream Analytics

### Real-Time Website Activity Tracking and Analytics Dashboard

## Project Overview

Website Clickstream Analytics is a real-time data engineering project that tracks and analyzes user activities on an e-commerce website.

The system collects user events such as page views, product views, and purchase button clicks. Apache Kafka handles real-time event streaming, Python processes the events, MySQL stores the data, and Streamlit displays the analytics through an interactive dashboard.

## Project Architecture

```text
       Demo Shopping Website
             (Flask)
                |
                v
          Apache Kafka
        (Event Streaming)
                |
                v
       Python Analytics Worker
        (Event Processing)
                |
                v
             MySQL
        (Data Storage)
                |
                v
       Streamlit Dashboard
       (Data Visualization)
```

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Event processing |
| Apache Kafka | Real-time event streaming |
| MySQL | Database storage |
| Flask | Demo shopping website |
| Streamlit | Analytics dashboard |
| Pandas | Data handling |
| HTML, CSS, JavaScript | Frontend development |
| Git & GitHub | Version control |

## Key Features

- **Page View Tracking:** Automatically tracks website visits.
- **Product View Tracking:** Records product views.
- **Purchase Event Tracking:** Records Buy Now button clicks as demo purchase events.
- **Unique User Analysis:** Counts distinct user IDs.
- **Real-Time Dashboard:** Automatically refreshes analytics.
- **Product-Wise Analysis:** Displays the most viewed products.
- **Recent Activity:** Shows the latest website events.
- **Conversion Rate:** Calculates a demo purchase-to-product-view percentage.

## Dashboard Analytics

The dashboard displays:

- Total Page Views
- Total Product Views
- Total Purchases
- Unique Users
- Conversion Rate
- Website Activity Overview
- Most Viewed Products
- Recent Website Events

## Project Structure

```text
website-clickstream-analytics/
│
├── demo_website/
│   ├── app.py
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── script.js
│       └── style.css
│
├── analytics_worker.py
├── consumer.py
├── producer.py
├── dashboard.py
├── config.example.py
├── requirements.txt
├── .gitignore
└── README.md
```

## How It Works

1. A user visits the demo shopping website.
2. JavaScript captures website activities.
3. Flask sends the generated events to Kafka.
4. The Python analytics worker consumes events from Kafka.
5. Processed event records are stored in MySQL.
6. Streamlit retrieves the stored data and displays analytics.
7. The dashboard refreshes automatically to show updated results.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/nandhiniram33/website-clickstream-analytics.git
cd website-clickstream-analytics
```

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL

Create the database:

```sql
CREATE DATABASE clickstream_db;
```

Create the events table:

```sql
USE clickstream_db;

CREATE TABLE website_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id VARCHAR(50),
    event VARCHAR(50),
    page VARCHAR(100),
    product VARCHAR(100),
    event_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 5. Configure Application

Copy the example configuration:

```bash
cp config.example.py config.py
```

Update `config.py` with your MySQL username and password.

### 6. Start MySQL, ZooKeeper and Kafka

Start MySQL:

```bash
sudo service mysql start
```

Start ZooKeeper and Kafka in separate terminals.

### 7. Start the Analytics Worker

```bash
python analytics_worker.py
```

### 8. Start the Demo Website

```bash
python demo_website/app.py
```

Open:

http://localhost:5000

### 9. Start the Streamlit Dashboard

In another terminal:

```bash
streamlit run dashboard.py
```

Open:

http://localhost:8501

## Learning Outcomes

- Understanding real-time data engineering pipelines.
- Working with Apache Kafka and event streaming.
- Processing streaming data using Python.
- Integrating Python applications with MySQL.
- Building interactive dashboards using Streamlit.
- Understanding end-to-end data flow.

## Future Enhancements

- Add advanced user behavior analytics.
- Implement session-based tracking.
- Integrate more visualization features.
- Improve event deduplication and processing reliability.

## Author

**Nandhini R**

GitHub: [nandhiniram33](https://github.com/nandhiniram33)

---

*Note: The Buy Now button generates a demo purchase event. It does not process actual payments. The conversion rate is a simplified project metric.*
