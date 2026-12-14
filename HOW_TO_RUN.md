# Sweet Paradise - Step-by-Step Run Guide

Use Ubuntu/WSL for every project command below. Open a separate Ubuntu/WSL terminal for each service.

## 1. Open the project folder

In your first Ubuntu/WSL terminal:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
```

Set the local database variables:

```bash
export MYSQL_HOST=localhost
export MYSQL_PORT=3306
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
export KAFKA_SERVER=localhost:9092
export KAFKA_TOPIC=website-events
```

These are demo/local values. Do not commit real passwords to GitHub.

---

## 2. Start MySQL

Open another Ubuntu/WSL terminal:

```bash
sudo service mysql start
sudo service mysql status
```

MySQL is running when `sudo service mysql status` does not report that it is stopped.

Test the database:

```bash
mysql -u clickstream_user -pClickstream@123 -D clickstream_db \
-e "SHOW TABLES;"
```

---

## 3. Start Kafka

Open another Ubuntu/WSL terminal:

```bash
cd /home/nandhini/kafka_2.13-3.9.2
bin/kafka-server-start.sh config/kraft/server.properties
```

Leave this terminal open.

Verify Kafka in another terminal:

```bash
cd /home/nandhini/kafka_2.13-3.9.2
bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
```

The topic `website-events` should appear. It is okay if this is the first time it is being shown.

If the topic is missing, create it safely with the existing name and one partition:

```bash
cd /home/nandhini/kafka_2.13-3.9.2
bin/kafka-topics.sh \
--bootstrap-server localhost:9092 \
--create --if-not-exists \
--topic website-events \
--partitions 1 \
--replication-factor 1
```

Do not delete or recreate this topic for normal startup.

Stop Kafka only when ending all work:

```text
Press Ctrl+C in the Kafka terminal.
```

---

## 4. Start the Analytics Worker

Open another Ubuntu/WSL terminal:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
export KAFKA_TOPIC=website-events
export KAFKA_SERVER=localhost:9092
python analytics_worker.py
```

Leave this terminal open.

Expected message:

```text
Sweet Shop Analytics Worker Started!
Waiting for website events...
```

The worker consumes Kafka and inserts events into the existing `website_events` MySQL table.

Stop the worker:

```text
Press Ctrl+C.
```

---

## 5. Start Sweet Paradise

Open another Ubuntu/WSL terminal:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
export KAFKA_TOPIC=website-events
export KAFKA_SERVER=localhost:9092
python demo_website/app.py
```

Leave this terminal open.

Open in Windows browser:

```text
http://127.0.0.1:5000
```

Stop the website:

```text
Press Ctrl+C.
```

---

## 6. Start Streamlit Dashboard

Open another Ubuntu/WSL terminal:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
streamlit run dashboard.py
```

Leave this terminal open.

Open in Windows browser:

```text
http://127.0.0.1:8501
```

The dashboard refreshes Section A every 2 seconds. Section A shows:

- Page Views
- Product Views
- Add to Cart
- Purchases
- Confirmed Demo Orders
- Unique Users
- Demo Conversion
- Product-wise charts
- Recent events
- Last Updated timestamp
- Auto Refresh status

Stop Streamlit:

```text
Press Ctrl+C.
```

---

## 7. Start Apache Airflow

Open another Ubuntu/WSL terminal:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export PATH="$PWD/.venv/bin:/usr/bin:/bin"
export AIRFLOW_HOME=/home/nandhini/airflow
export SWEET_SHOP_PROJECT_PATH=/home/nandhini/clickstream-kafka
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
airflow standalone
```

Leave this terminal open.

Wait 20–40 seconds, then open:

```text
http://127.0.0.1:8080
```

Login:

```text
Username: admin
Password: 9h2yFFyvKyTMw3UF
```

Stop Airflow:

```text
Press Ctrl+C.
```

---

## 8. Run the Airflow DAG manually

After Airflow opens:

1. Open **Dags**.
2. Find `sweet_shop_analytics_pipeline`.
3. Move the pause switch to the active/unpaused state.
4. Click **Trigger DAG**.
5. Open the latest DAG Run.
6. Confirm all six tasks show `Success`:
   - `extract_events`
   - `validate_events`
   - `clean_events`
   - `generate_daily_summary`
   - `store_daily_summary`
   - `pipeline_completion`

Terminal alternative:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export PATH="$PWD/.venv/bin:/usr/bin:/bin"
export AIRFLOW_HOME=/home/nandhini/airflow
export SWEET_SHOP_PROJECT_PATH=/home/nandhini/clickstream-kafka
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
airflow dags unpause sweet_shop_analytics_pipeline
airflow dags trigger sweet_shop_analytics_pipeline
```

Check the recent runs:

```bash
airflow dags list-runs sweet_shop_analytics_pipeline --limit 5
```

---

## 9. Verify MySQL batch data

In a separate Ubuntu/WSL terminal:

```bash
mysql -u clickstream_user -pClickstream@123 -D clickstream_db \
-e "SELECT * FROM sweet_shop_daily_summary ORDER BY summary_date DESC LIMIT 5;"
```

To verify raw events:

```bash
mysql -u clickstream_user -pClickstream@123 -D clickstream_db \
-e "SELECT id,user_id,event,page,product,price,event_time FROM website_events ORDER BY id DESC LIMIT 20;"
```

---

## 10. Test live dashboard updates

1. Open Sweet Paradise at `http://127.0.0.1:5000`.
2. Open Streamlit at `http://127.0.0.1:8501`.
3. Keep both browser tabs open.
4. In Sweet Paradise:
   - View a product
   - Add a product to cart
   - Confirm an order or use the Buy Now flow
5. Wait up to 2 seconds.
6. Watch Section A update in Streamlit.
7. Check `Last Updated` to confirm that the fragment refreshed.

Do not manually refresh the Streamlit browser page.

---

## 11. Check a component if it does not work

### Website does not open

Check Flask terminal for errors and run:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
python demo_website/app.py
```

### Kafka event cannot reach MySQL

Check Kafka:

```bash
cd /home/nandhini/kafka_2.13-3.9.2
bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
```

Check the worker terminal. If the worker stopped, restart:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
python analytics_worker.py
```

### Streamlit does not update

Check port `8501`:

```bash
ss -ltn | grep 8501
```

Restart Streamlit:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
streamlit run dashboard.py
```

Ensure Kafka and the analytics worker are both running.

### Airflow does not open

Wait 30 seconds after `airflow standalone`.

Check port `8080`:

```bash
ss -ltn | grep 8080
```

If the UI is still unavailable, restart:

```bash
cd /home/nandhini/clickstream-kafka
source .venv/bin/activate
export PATH="$PWD/.venv/bin:/usr/bin:/bin"
export AIRFLOW_HOME=/home/nandhini/airflow
export SWEET_SHOP_PROJECT_PATH=/home/nandhini/clickstream-kafka
export MYSQL_USER=clickstream_user
export MYSQL_PASSWORD=Clickstream@123
export MYSQL_DATABASE=clickstream_db
airflow standalone
```

---

## 12. Stop everything

Press `Ctrl+C` in each open terminal, in this order:

1. Airflow
2. Streamlit
3. Sweet Paradise
4. Analytics Worker
5. Kafka
6. MySQL

Stop MySQL:

```bash
sudo service mysql stop
```

Do not delete Kafka topics, truncate MySQL tables or reset Kafka offsets when stopping the project.
