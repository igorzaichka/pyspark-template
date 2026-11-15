"""Manual example job; one run owns every stage of a single pipeline."""

from pathlib import Path

from databricks.bundles.jobs import Job, Library, NotebookTask, Task

medallion_example = Job(
    name="medallion_example",
    tasks=[
        Task(
            task_key="customer_pipeline",
            existing_cluster_id="${var.existing_cluster_id}",
            notebook_task=NotebookTask(
                notebook_path="${workspace.file_path}/databricks/notebooks/example_pipeline.py",
                base_parameters={"config_path": "${workspace.file_path}/examples/customer_pipeline.json"},
            ),
            libraries=[Library(whl=str(Path(__file__).resolve().parents[2] / "dist" / "*.whl"))],
        )
    ],
    max_concurrent_runs=1,
    queue={"enabled": True},
)
