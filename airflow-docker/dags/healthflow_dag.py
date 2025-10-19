from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime
import subprocess
import os

# ---- Define default DAG args ----
default_args = {
    "owner": "srajit",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 1,
}

# ---- DAG definition ----
with DAG(
    dag_id="healthflow_etl",
    default_args=default_args,
    description="Healthcare ETL → Validation → Load to PostgreSQL",
    schedule_interval="@daily",
    start_date=datetime(2025, 10, 10),
    catchup=False,
    tags=["healthcare", "etl"],
) as dag:

    def run_script(script_name):
        script_path = f"/Users/srajitrastogi/Desktop/HealthFlow/scripts/{script_name}"
        subprocess.run(["python3", script_path], check=True)

    extract_task = PythonOperator(
        task_id="extract",
        python_callable=run_script,
        op_args=["extract_healthcare.py"],
    )

    transform_task = PythonOperator(
        task_id="transform",
        python_callable=run_script,
        op_args=["transform.py"],
    )

    validate_task = PythonOperator(
        task_id="validate",
        python_callable=run_script,
        op_args=["validate.py"],
    )

    load_task = PythonOperator(
        task_id="load",
        python_callable=run_script,
        op_args=["load_to_db.py"],
    )

    # ---- Define flow ----
    extract_task >> transform_task >> validate_task >> load_task
