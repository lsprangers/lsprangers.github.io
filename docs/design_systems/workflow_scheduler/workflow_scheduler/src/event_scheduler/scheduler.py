# Handles the scheduling, DAG, and DFS items for our
#   job dependency graphs

# General flow is
# New request --> 
#   QUEUED + event_queue --> 
#   dependency check --> 
#   DISPATCHING + outbox -->
#   compute plane


from importlib.resources import files
from uuid import UUID, uuid5, NAMESPACE_URL

from psycopg.rows import dict_row

from event_scheduler.db import get_connection
from event_scheduler.utils import load_sql


def requeue_graph_executions(cursor, job_id: UUID):
    """
    This looks to find all nodes apart of a recently completed jobs DAG       
     who are queued and re-insert them into the event queue for processing"""
    cursor.execute(
        load_sql("requeue_existing_queued_job.sql"),
        {"job_id": job_id},
    )

def handle_execution_completed(cursor, run_id: UUID):
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            # Find the completed execution from api/complete
            cursor.execute(
                load_sql("get_execution.sql"),
                {"run_id": run_id},
            )
            execution = cursor.fetchone()
            if execution is None:
                raise ValueError(
                    f"Execution not found: {run_id}"
                )

            if execution["status"] != "COMPLETED":
                raise ValueError(
                    f"Execution is not completed: {run_id}"
                )

            # if there's other jobs apart of our DAG that have been queued and
            #   were waiting, deploy these before the immediate downstream ones
            requeue_graph_executions(cursor, execution["job_id"])

            # Find immediate downstream dependencies
            cursor.execute(
                load_sql("downstream_jobs.sql"),
                {"job_id": execution["job_id"]},
            )

            downstream_ids = [
                row["downstream_job_id"]
                for row in cursor.fetchall()
            ]

            if not downstream_ids:
                return

            # Serialize concurrent downstream scheduling
            cursor.execute(
                load_sql("lock_downstream_jobs.sql"),
                {"job_ids": downstream_ids},
            )

            # Create downstream execution requests.
            for job_id in downstream_ids:
                event_id = uuid5(
                    NAMESPACE_URL,
                    f"downstream:{run_id}:{job_id}",
                )

                cursor.execute(
                    # queue each of the downstream job ID's if they
                    #   aren't already queued
                    load_sql("queue_downstream_executions.sql"),
                    {
                        "job_id": job_id,
                        "event_id": event_id,
                    },
                )


def handle_dispatch_requested(cursor, run_id: UUID):
    # Retrieve the execution
    cursor.execute(
        load_sql("get_execution.sql"),
        {"run_id": run_id},
    )

    execution = cursor.fetchone()

    if execution is None:
        raise ValueError(f"Execution not found: {run_id}")

    # Duplicate or stale scheduling event
    if execution["status"] != "QUEUED":
        return

    job_id = execution["job_id"]

    # Lock the entire connected dependency graph
    cursor.execute(
        load_sql("lock_dependency_graph.sql"),
        {"job_id": job_id},
    )

    # Recheck after acquiring locks
    cursor.execute(
        load_sql("get_execution.sql"),
        {"run_id": run_id},
    )

    execution = cursor.fetchone()

    if execution["status"] != "QUEUED":
        return

    # Check for active ancestors or descendants
    cursor.execute(
        load_sql("has_active_related_execution.sql"),
        {"job_id": job_id},
    )

    if cursor.fetchone()["blocked"]:
        # Execution stays QUEUED
        return

    # Reserve and write to the outbox atomically
    cursor.execute(
        load_sql("reserve_execution_for_dispatch.sql"),
        {"run_id": run_id},
    )


def handle_execution_failed(cursor, run_id: UUID):
    cursor.execute(
        load_sql("get_execution.sql"),
        {"run_id": run_id},
    )

    execution = cursor.fetchone()

    if execution is None:
        raise ValueError(f"Execution not found: {run_id}")

    if execution["status"] != "FAILED":
        raise ValueError(f"Execution is not failed: {run_id}")

    # if there's other jobs apart of our DAG that have been queued and
    #   were waiting, deploy these
    requeue_graph_executions(cursor, execution["job_id"])



import logging
import time

from psycopg.rows import dict_row

from event_scheduler.db import get_connection
from event_scheduler.utils import load_sql


logger = logging.getLogger(__name__)


def process_event(cursor, event):
    event_type = event["event_type"]
    run_id = event["run_id"]

    # mark as completed, check for downstream / other jobs in DAG
    if event_type == "EXECUTION_COMPLETED":
        handle_execution_completed(cursor, run_id)

    # mark as failed, checked for other jobs in DAG to run
    elif event_type == "EXECUTION_FAILED":
        handle_execution_failed(cursor, run_id)

    # call compute plane
    elif event_type == "DISPATCH_REQUESTED":
        handle_dispatch_requested(cursor, run_id)

    else:
        raise ValueError(f"Unknown event type: {event_type}")


def poll_once():
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute(load_sql("get_next_event.sql"))
            event = cursor.fetchone()

            if event is None:
                return False

            # Same cursor, same connection, same transaction
            if event["event_type"] == "EXECUTION_COMPLETED":
                handle_execution_completed(cursor, event["run_id"])

            elif event["event_type"] == "EXECUTION_FAILED":
                handle_execution_failed(cursor, event["run_id"])

            elif event["event_type"] == "DISPATCH_REQUESTED":
                handle_dispatch_requested(cursor, event["run_id"])

            else:
                raise ValueError(f"Unknown event type: {event['event_type']}")

            cursor.execute(
                load_sql("mark_event_processed.sql"),
                {"event_id": event["id"]},
            )

    # Transaction commits here
    return True

def run_scheduler(poll_interval_seconds=1):
    while True:
        try:
            if not poll_once():
                time.sleep(poll_interval_seconds)

        except Exception:
            logger.exception("Scheduler event processing failed")
            time.sleep(poll_interval_seconds)


# This should be a separate process ran in another python service
#   separate from the FastAPI
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_scheduler()
