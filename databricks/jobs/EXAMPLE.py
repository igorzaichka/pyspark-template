# Databricks notebook source
"""Example Databricks Asset Bundle job definition."""

from databricks.bundles.jobs import CronSchedule, Job, JobEmailNotifications, NotebookTask, Task

job_name = "EXAMPLE"
task_name = "example_task"
notebook_path = "jobs/__init__.py"

task_config = Task(task_key=task_name, notebook_task=NotebookTask(notebook_path=notebook_path))

schedule_config = CronSchedule(quartz_cron_expression="0 0/15 * * * ?", timezone_id="UTC")

email_notifications_config = JobEmailNotifications(on_failure=["test@mail.com"])

globals()[job_name] = Job(
    name=job_name,
    email_notifications=email_notifications_config,
    tasks=[task_config],
    schedule=schedule_config,
    max_concurrent_runs=1,
    queue={"enabled": False},
    performance_target="STANDARD",
)
