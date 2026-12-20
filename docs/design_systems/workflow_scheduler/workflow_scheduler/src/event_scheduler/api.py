
from importlib.resources import files
from uuid import UUID

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from psycopg.rows import dict_row
from event_scheduler.utils import load_sql

from event_scheduler.db import get_connection

app = FastAPI()

class RunRequest(BaseModel):
    # event_id comes from S3 path + version, some
    #   job request, or something else
    event_id: UUID


@app.post("/jobs/{job_id}/run")
def run_job(job_id: UUID, request: RunRequest):
    """
    This will queue up a job. We can request it to
        run with this endpoint, but it just insert
        into a queue technically
    This is ran on new file events, by upstream job
        completions, etc
    """
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            # idempotent place into job_executions. If that
            #   succeeds, place into event queue
            cursor.execute(
                load_sql("put_into_executions_and_event_queue.sql"),
                {
                    "job_id": job_id,
                    "event_id": request.event_id,
                },
            )

            result = cursor.fetchone()

            # is None when there are no conflicts
            if result is None:
                cursor.execute(
                    load_sql("get_execution_by_event.sql"),
                    {"event_id": request.event_id},
                )

                result = cursor.fetchone()

                if result["job_id"] != job_id:
                    raise HTTPException(
                        status_code=409,
                        detail="event_id belongs to another job",
                    )

    return {
        "run_id": result["run_id"],
        "status": "QUEUED",
    }

@app.post("/executions/{run_id}/complete")
def complete_execution(run_id: UUID):
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            # mark this job as completed and push 
            #   completion event into event queue
            cursor.execute(
                load_sql("set_job_to_complete_and_update_event_queue.sql"),
                {"run_id": run_id},
            )

            result = cursor.fetchone()

            if result is None:
                cursor.execute(
                    load_sql("get_completed_job.sql"),
                    {"run_id": run_id},
                )

                execution = cursor.fetchone()

                if execution is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Execution not found",
                    )

                if execution["status"] != "COMPLETED":
                    raise HTTPException(
                        status_code=409,
                        detail="Execution is not running",
                    )

    return {
        "run_id": run_id,
        "status": "COMPLETED",
    }


@app.post("/executions/{run_id}/fail")
def fail_execution(run_id: UUID):
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                load_sql(
                    "set_job_to_failed_and_update_event_queue.sql"
                ),
                {"run_id": run_id},
            )

            result = cursor.fetchone()

            if result is None:
                cursor.execute(
                    load_sql("get_completed_job.sql"),
                    {"run_id": run_id},
                )

                execution = cursor.fetchone()

                if execution is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Execution not found",
                    )

                if execution["status"] != "FAILED":
                    raise HTTPException(
                        status_code=409,
                        detail="Execution is not running",
                    )

    return {
        "run_id": run_id,
        "status": "FAILED",
    }
