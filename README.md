# Sweet Paradise and Clickstream Analytics

## Project overview

This project is an enhancement of the existing website clickstream analytics project. The demo website is now **Sweet Paradise**, a responsive Indian sweet shop. It tracks browser activity and sends events to Apache Kafka.

Apache Kafka provides real-time streaming. The Python analytics worker consumes the events and stores them in MySQL. Apache Airflow provides separate scheduled batch processing, validation, cleaning and daily aggregation. Streamlit displays both real-time and batch results.

The Buy Now button only creates a demo purchase event. It does not process a real payment.

## Architecture

```text
Sweet Paradise (Flask + HTML + CSS + JavaScript)
                         |
                         | supported website events
                         v
                  Apache Kafka
               topic: website-events
                         |
                         v
             analytics_worker.py
                         |
                         v
                 MySQL raw events
                  website_events
                         |
                         +----------------------+
                         v                      v
             Streamlit dashboard       Apache Airflow DAG
             real-time section        sweet_shop_analytics_pipeline
                                                |
                                                v
                                      Daily summary table
                                  sweet_shop_daily_summary
```

Kafka and Airflow have separate responsibilities. Kafka streams live interactions. Airflow reads stored MySQL records only during scheduled batch runs.

## Complete beginner run guide

For the easiest end-to-end startup instructions, open [HOW_TO_RUN.md](./HOW_TO_RUN.md).

It provides separate terminal commands for MySQL, Kafka, the analytics worker, Sweet Paradise, Streamlit and Airflow.

## Sweet shop events

Supported event types:

- `page_view`
- `product_view`
- `add_to_cart`
- `purchase`
- `remove_from_cart`
- `search`
- `category_filter`
- `checkout_started`
- `payment_method_selected`
- `order_confirmed`

Example event:

```json
{
  "user_id": "U101",
  "event": "product_view",
  "page": "home",
  "product": "Gulab Jamun",
  "price": 120
}
```

The browser uses `localStorage` to keep a stable unique user ID.

## Products

| Product | Price |
|---|---:|
| Gulab Jamun | ₹120 |
| Mysore Pak | ₹180 |
| Kaju Katli | ₹350 |
| Laddu | ₹150 |
| Jangiri | ₹130 |
| Milk Peda | ₹200 |

## Database design

The existing `clickstream_db` database and `website_events` table are preserved.

The migration adds:

- `price`
- `kafka_partition`
- `kafka_offset`
- a unique Kafka partition/offset index
- `sweet_shop_daily_summary`
- `sweet_shop_rejected_events`

Run the migration after starting MySQL:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=your_mysql_username
export MYSQL_PASSWORD=your_mysql_password
export MYSQL_DATABASE=clickstream_db
python scripts/migrate_database.py
```

Never commit MySQL passwords or credentials. `config.py` is ignored by Git and should read environment variables.

## Project structure

```text
demo_website/
  app.py
  templates/index.html
  static/script.js
  static/style.css
  static/images/*.svg
dags/
  sweet_shop_analytics_pipeline.py
scripts/
  batch_pipeline.py
  migrate_database.py
analytics_reset.json
analytics_reset.py
start_sweet_paradise.sh
analytics_worker.py
consumer.py
dashboard.py
producer.py
config.py
config.example.py
requirements.txt
README.md
```

## Installation

Use Ubuntu/WSL:

```bash
cd /home/nandhini/clickstream-kafka
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The project already has a `.venv` and can usually continue using it instead of creating another environment.

Configure environment variables for MySQL and Kafka:

```bash
export MYSQL_HOST=localhost
export MYSQL_PORT=3306
export MYSQL_USER=your_mysql_username
export MYSQL_PASSWORD=your_mysql_password
export MYSQL_DATABASE=clickstream_db
export KAFKA_SERVER=localhost:9092
export KAFKA_TOPIC=website-events
```

Start MySQL:

```bash
sudo service mysql start
```

Start ZooKeeper and Kafka in separate Ubuntu/WSL terminals if they are not already running. Do not change the topic or broker port.

## Start the complete project from one script

Use Ubuntu/WSL. The script starts existing MySQL, Kafka, the analytics worker, Flask, Streamlit and Airflow services. It does not delete MySQL records, reset Kafka offsets or create a new topic when `website-events` already exists.

From the project folder:

```bash
cd /home/nandhini/clickstream-kafka
chmod +x start_sweet_paradise.sh
./start_sweet_paradise.sh
```

The script asks for the MySQL username and password when environment variables are not already set.

Environment variables may instead be supplied before startup:

```bash
export MYSQL_USER=your_mysql_username
export MYSQL_PASSWORD=your_mysql_password
export MYSQL_DATABASE=clickstream_db
./start_sweet_paradise.sh
```

Do not put real credentials into Git or in `start_sweet_paradise.sh`.

After startup, open:

- Sweet Paradise: `http://127.0.0.1:5000`
- Streamlit: `http://127.0.0.1:8501`
- Airflow: `http://127.0.0.1:8080`

Startup logs are stored in:

```text
logs/kafka.log
logs/analytics_worker.log
logs/flask.log
logs/streamlit.log
logs/airflow.log
```

To stop the script's services, stop them individually or use separate terminal sessions/process controls. The script does not use Kafka topic deletion or MySQL truncation.

## Run the website

Terminal 1:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=your_mysql_username
export MYSQL_PASSWORD=your_mysql_password
python demo_website/app.py
```

Open `http://localhost:5000`.

The website remains available when Kafka is stopped, but event submission will show a delivery error until Kafka is running.

## Run the real-time worker

Terminal 2:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=your_mysql_username
export MYSQL_PASSWORD=your_mysql_password
python analytics_worker.py
```

The worker uses a stable consumer group and manual offset commits. Kafka partition/offset values prevent duplicate raw event insertion.

The existing console consumer can also be run:

```bash
python consumer.py
```

## Run the Streamlit dashboard

Terminal 3:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=your_mysql_username
export MYSQL_PASSWORD=your_mysql_password
streamlit run dashboard.py
```

Open `http://localhost:8501`.

### Real-time section

- Page views
- Product views
- Add-to-cart events
- Purchases
- Unique users
- Product-wise views and purchases
- Recent website events

### Airflow batch section

- Daily page views
- Daily product views
- Daily add-to-cart count
- Daily purchases
- Daily unique users
- Total purchase event value
- Most popular sweet
- Historical trend charts

If no batch summary exists, the dashboard shows a friendly setup message.

## Apache Airflow setup

Airflow 3.4.1 was installed in the existing project `.venv` for this workspace. The project DAG directory is also copied to the local Airflow DAG folder:

```text
dags/sweet_shop_analytics_pipeline.py
```

Set this environment variable if your project is outside the default DAG worker path:

```bash
export SWEET_SHOP_PROJECT_PATH=/home/nandhini/clickstream-kafka
```

The DAG ID is `sweet_shop_analytics_pipeline`. It runs every day at midnight and is `catchup=False`.

Tasks:

1. `extract_events`: reads one date interval from MySQL.
2. `validate_events`: separates missing fields, invalid events, products and prices.
3. `clean_events`: removes duplicates from the batch dataset and stores rejected records separately.
4. `generate_daily_summary`: calculates the daily Sweet Paradise metrics.
5. `store_daily_summary`: upserts the summary using `summary_date` as the primary key.
6. `pipeline_completion`: logs extracted, cleaned, duplicate and rejected counts.

The DAG does not run a Kafka consumer.

## Airflow commands

If Airflow is installed:

```bash
cd /home/nandhini/clickstream-kafka
export AIRFLOW_HOME=~/airflow
export SWEET_SHOP_PROJECT_PATH=/home/nandhini/clickstream-kafka
airflow dags list
airflow dags test sweet_shop_analytics_pipeline <YYYY-MM-DD>
```

Use the Airflow UI to trigger the DAG manually. Re-running the DAG for the same date safely updates that day's summary row.

## Testing checklist

1. Open `http://localhost:5000` and confirm Sweet Paradise loads.
2. Confirm all six sweet cards and local SVG images are visible.
3. View a product, add it to the cart and use Buy Now.
4. Confirm confirmation text appears.
5. Inspect the `website-events` Kafka topic.
6. Start the worker and confirm rows appear in `website_events`.
7. Open the Streamlit dashboard and confirm real-time metrics update.
8. Start or configure Airflow and confirm the DAG appears.
9. Trigger `sweet_shop_analytics_pipeline`.
10. Confirm extraction, validation, cleaning and summary tasks succeed.
11. Confirm `sweet_shop_daily_summary` contains one upserted row per date.
12. Confirm the Streamlit batch section shows the summary and historical trends.

## Sweet Paradise e-commerce features

- 30-sweet catalog with descriptions, categories, prices and unique local product artwork
- Search and category filters
- Product detail modal with quantity and related sweets
- Persistent browser cart with quantity updates, removal and demo coupons
- Checkout field validation and sample-address guidance
- COD, UPI demo, dummy-card and net-banking demo payment screens
- Randomizable card-payment failure plus demo success confirmation
- Persistent demo order history using browser `localStorage`
- Existing Kafka `/track` integration preserved and expanded for storefront events
- Raw MySQL events preserved; optional order/quantity/event metadata added safely
- Existing Airflow DAG preserved and confirmed-demo-order metrics added
- Streamlit real-time and batch sections remain separated

### Current verification status

Verified in this workspace:

- MySQL migration runs successfully and can be rerun.
- The existing raw event table is preserved.
- Safe extra `price` and Kafka deduplication columns were added.
- Daily summary and rejected-event tables exist.
- Batch extraction, validation, cleaning and summary functions run successfully.
- A rerunnable daily summary was stored and safely upserted.
- Sweet Paradise renders with HTTP 200 and all product names/images.
- Invalid Flask events return an explicit 400-style validation response.
- Kafka is running locally on `localhost:9092`.
- The existing `website-events` topic is available with one partition.
- Browser and API events reach Kafka and the analytics worker writes them to MySQL.
- Duplicate-safe Kafka partition/offset handling is active.
- Browser localStorage creates and reuses a unique user ID.
- Airflow 3.4.1 is installed in the existing project virtual environment.
- The `sweet_shop_analytics_pipeline` DAG is discoverable in Airflow.
- Scheduled and manually triggered DAG runs complete all six tasks successfully.
- The final daily summary contains live product, purchase and conversion values.
- Streamlit is live and displays both real-time and Airflow batch analytics.
- All changed Python files compile successfully.
- The complete project can start with `start_sweet_paradise.sh`.
- The dashboard analytics reset timestamp is stored and applied to real-time and batch calculations.
- The 30-item catalog and 30 unique local SVG assets load successfully.
- Search and category filtering work in the browser.
- Product modal, cart quantity updates, coupon totals and localStorage persistence work.
- Checkout, COD, card success/failure, UPI interface and net-banking interface were browser-tested.
- Demo order confirmation and My Orders display work.
- Kafka received the completed browser event flow and MySQL stored the extra event metadata.
- Final Airflow manual run completed successfully with confirmed-order aggregation.

Live local endpoints:

- Sweet Paradise: `http://localhost:5000`
- Streamlit dashboard: `http://localhost:8501`
- Airflow UI: `http://localhost:8080`

## Analytics reset timestamp

The safe Sweet Paradise analytics reset is stored in `analytics_reset.json` at the project root:

```json
{
  "start_timestamp": "2026-12-14T15:19:58+05:30",
  "reason": "Fresh Sweet Paradise analytics start after electronics-to-Sweet-Paradise conversion"
}
```

The dashboard and Airflow batch extraction read this timestamp. Raw MySQL records remain untouched, and only events with `event_time >=` the timestamp are included. Batch histories with a `summary_date` before the reset date are excluded from the dashboard. An environment override is also supported:

```bash
export SWEET_ANALYTICS_RESET_AT="2026-12-14T15:19:58+05:30"
```

To create a genuinely new reset, stop the dashboard briefly, update this JSON timestamp, and trigger the Airflow DAG once for the current date.

## Technologies

- Python
- Flask
- Apache Kafka
- Kafka Python
- MySQL
- Apache Airflow
- Streamlit
- Pandas
- HTML
- CSS
- JavaScript
