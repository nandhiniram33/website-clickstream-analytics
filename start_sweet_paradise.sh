#!/usr/bin/env bash

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

mkdir -p "$PROJECT_DIR/logs"
echo "Starting Sweet Paradise..."

if ! command -v mysql >/dev/null 2>&1; then
    echo "MySQL client not found in Ubuntu/WSL."
    exit 1
fi

sudo service mysql start >/dev/null 2>&1 || true

: "${MYSQL_HOST:=localhost}"
: "${MYSQL_PORT:=3306}"
: "${MYSQL_DATABASE:=clickstream_db}"
: "${KAFKA_SERVER:=localhost:9092}"
: "${KAFKA_TOPIC:=website-events}"

if [ -z "${MYSQL_USER:-}" ]; then
    read -r -p "MySQL username: " MYSQL_USER
fi
if [ -z "${MYSQL_PASSWORD:-}" ]; then
    read -r -s -p "MySQL password: " MYSQL_PASSWORD
    echo
fi

export MYSQL_HOST MYSQL_PORT MYSQL_DATABASE MYSQL_USER MYSQL_PASSWORD
export KAFKA_SERVER KAFKA_TOPIC

if [ ! -x "$PROJECT_DIR/.venv/bin/python" ]; then
    echo "Existing project virtual environment not found at $PROJECT_DIR/.venv"
    exit 1
fi

export PATH="$PROJECT_DIR/.venv/bin:/usr/bin:/bin"

KAFKA_DIR="/home/nandhini/kafka_2.13-3.9.2"
KAFKA_CONFIG="$KAFKA_DIR/config/kraft/server.properties"

if command -v ss >/dev/null 2>&1 && ss -ltn | grep -q ':9092'; then
    echo "Kafka is already listening on 9092."
else
    if [ -x "$KAFKA_DIR/bin/kafka-server-start.sh" ] && [ -f "$KAFKA_CONFIG" ]; then
        if [ ! -f /tmp/kraft-combined-logs/meta.properties ]; then
            CLUSTER_ID="$("$KAFKA_DIR/bin/kafka-storage.sh" random-uuid)"
            "$KAFKA_DIR/bin/kafka-storage.sh" format \
                -t "$CLUSTER_ID" \
                -c "$KAFKA_CONFIG" >/dev/null
        fi
        nohup "$KAFKA_DIR/bin/kafka-server-start.sh" "$KAFKA_CONFIG" \
            >"$PROJECT_DIR/logs/kafka.log" 2>&1 &
        echo "Kafka started."
    else
        echo "Existing Kafka installation was not found."
        echo "Expected: $KAFKA_DIR"
        exit 1
    fi
fi

for _ in $(seq 1 30); do
    if ss -ltn | grep -q ':9092'; then
        break
    fi
    sleep 1
done

if ss -ltn | grep -q ':9092'; then
    "$KAFKA_DIR/bin/kafka-topics.sh" \
        --bootstrap-server "$KAFKA_SERVER" \
        --create --if-not-exists \
        --topic "$KAFKA_TOPIC" \
        --partitions 1 \
        --replication-factor 1 \
        >/dev/null
    echo "Kafka topic '$KAFKA_TOPIC' is available."
else
    echo "Kafka did not become ready on port 9092."
    exit 1
fi

if ! pgrep -f "analytics_worker.py" >/dev/null; then
    nohup "$PROJECT_DIR/.venv/bin/python" "$PROJECT_DIR/analytics_worker.py" \
        >"$PROJECT_DIR/logs/analytics_worker.log" 2>&1 &
    echo "Analytics worker started."
else
    echo "Analytics worker is already running."
fi

if ! ss -ltn | grep -q ':5000'; then
    nohup "$PROJECT_DIR/.venv/bin/python" "$PROJECT_DIR/demo_website/app.py" \
        >"$PROJECT_DIR/logs/flask.log" 2>&1 &
    echo "Flask website starting."
else
    echo "Port 5000 is already in use."
fi

if ! ss -ltn | grep -q ':8501'; then
    nohup "$PROJECT_DIR/.venv/bin/streamlit" run "$PROJECT_DIR/dashboard.py" \
        --server.address 127.0.0.1 \
        --server.port 8501 \
        --server.headless true \
        >"$PROJECT_DIR/logs/streamlit.log" 2>&1 &
    echo "Streamlit dashboard starting."
else
    echo "Port 8501 is already in use."
fi

export AIRFLOW_HOME="/home/nandhini/airflow"
export SWEET_SHOP_PROJECT_PATH="$PROJECT_DIR"
mkdir -p "$AIRFLOW_HOME/dags"
cp "$PROJECT_DIR/dags/sweet_shop_analytics_pipeline.py" "$AIRFLOW_HOME/dags/"

if [ ! -f "$AIRFLOW_HOME/airflow.db" ]; then
    "$PROJECT_DIR/.venv/bin/airflow" db migrate >/dev/null
fi

if ! ss -ltn | grep -q ':8080'; then
    nohup "$PROJECT_DIR/.venv/bin/airflow" standalone \
        >"$PROJECT_DIR/logs/airflow.log" 2>&1 &
    echo "Airflow standalone starting."
else
    echo "Airflow UI is already listening on 8080."
fi

echo
echo "Sweet Paradise: http://127.0.0.1:5000"
echo "Streamlit dashboard: http://127.0.0.1:8501"
echo "Airflow UI: http://127.0.0.1:8080"
echo
echo "Logs:"
echo "  $PROJECT_DIR/logs"
echo
echo "Airflow may take 20–40 seconds to become ready."
