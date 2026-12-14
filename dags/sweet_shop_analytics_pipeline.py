import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.environ.get("SWEET_SHOP_PROJECT_PATH", "/home/nandhini/clickstream-kafka"))

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator

from scripts.batch_pipeline import (
    clean_events,
    extract_events,
    generate_daily_summary,
    pipeline_completion,
    store_daily_summary,
    validate_events,
)


def extract(**context):
    start = context.get("data_interval_start")
    if start is None:
        start = context.get("logical_date") or context.get("run_after")
    if start is None:
        from datetime import datetime
        start = datetime.now(timezone.utc)
    end = context.get("data_interval_end")
    if end is None:
        end = start + timedelta(days=1)
    if end.date() <= start.date():
        end = start + timedelta(days=1)
    return extract_events(
        start_date=start.date(),
        end_date=end.date(),
    )


def validate(ti, **_):
    return validate_events(ti.xcom_pull(task_ids="extract_events"))


def clean(ti, **_):
    return clean_events(ti.xcom_pull(task_ids="validate_events"))


def generate(ti, **_):
    return generate_daily_summary(
        ti.xcom_pull(task_ids="clean_events"),
        ti.xcom_pull(task_ids="extract_events"),
    )


def store(ti, **_):
    return store_daily_summary(ti.xcom_pull(task_ids="generate_daily_summary"))


def complete(ti, **_):
    return pipeline_completion(
        ti.xcom_pull(task_ids="store_daily_summary"),
        ti.xcom_pull(task_ids="clean_events"),
        ti.xcom_pull(task_ids="extract_events"),
    )


with DAG(
    dag_id="sweet_shop_analytics_pipeline",
    description="Daily Sweet Paradise batch analytics pipeline",
    schedule="0 0 * * *",
    start_date=datetime(2026, 12, 14, tzinfo=timezone.utc),
    catchup=False,
    dagrun_timeout=timedelta(minutes=30),
    tags=["sweet-paradise", "batch-analytics"],
) as dag:
    extract_task = PythonOperator(task_id="extract_events", python_callable=extract)
    validate_task = PythonOperator(task_id="validate_events", python_callable=validate)
    clean_task = PythonOperator(task_id="clean_events", python_callable=clean)
    generate_task = PythonOperator(task_id="generate_daily_summary", python_callable=generate)
    store_task = PythonOperator(task_id="store_daily_summary", python_callable=store)
    complete_task = PythonOperator(task_id="pipeline_completion", python_callable=complete)

    extract_task >> validate_task >> clean_task >> generate_task >> store_task >> complete_task
