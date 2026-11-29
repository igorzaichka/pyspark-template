"""Databricks App: recent runs of the medallion example job, with a run-now action.

Uses the Jobs API as the app service principal; the bundle grants it CAN_MANAGE_RUN on the
job and injects its ID as ``MEDALLION_JOB_ID``. No SQL warehouse: pipeline work runs on the
job's own compute. Streamlit, pandas and the Databricks SDK ship with the Apps runtime.
"""

import os
from datetime import datetime, timezone
from itertools import islice

import pandas as pd
import streamlit as st
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.jobs import BaseRun

RUN_LIMIT = 25


def _timestamp(millis: int | None) -> datetime | None:
    return datetime.fromtimestamp(millis / 1000, tz=timezone.utc) if millis else None


def _row(run: BaseRun) -> dict[str, object]:
    status = run.status
    return {
        "run_id": run.run_id,
        "state": status.state.value if status and status.state else None,
        "result": (
            status.termination_details.code.value
            if status and status.termination_details and status.termination_details.code
            else None
        ),
        "trigger": run.trigger.value if run.trigger else None,
        "started_utc": _timestamp(run.start_time),
        "duration_min": round(run.run_duration / 60000, 1) if run.run_duration else None,
        "url": run.run_page_url,
    }


@st.cache_data(ttl=30, show_spinner=False)
def recent_runs(job_id: int) -> pd.DataFrame:
    """Return the latest runs of the job, newest first."""
    runs = WorkspaceClient().jobs.list_runs(job_id=job_id, limit=RUN_LIMIT)
    return pd.DataFrame([_row(run) for run in islice(runs, RUN_LIMIT)])


job_id = int(os.environ["MEDALLION_JOB_ID"])
st.set_page_config(page_title="Medallion monitor", layout="wide")
st.title("Medallion example job")

if st.button("Run now", type="primary"):
    run = WorkspaceClient().jobs.run_now(job_id=job_id)
    recent_runs.clear()
    st.success(f"Queued run {run.run_id}. Runs queue behind an active run (max concurrency 1).")

st.dataframe(
    recent_runs(job_id),
    hide_index=True,
    use_container_width=True,
    column_config={"url": st.column_config.LinkColumn("run page")},
)
