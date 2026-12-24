"""PostgreSQL integration tests for event_scheduler.

Requires an initialized, disposable PostgreSQL database. These tests DELETE all
scheduler data between cases. Run against the test Compose database, never prod.
"""
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi import HTTPException
from psycopg.rows import dict_row

from event_scheduler.api import RunRequest, complete_execution, fail_execution, run_job
from event_scheduler.db import get_connection
from event_scheduler.scheduler import (
    handle_dispatch_requested,
    handle_execution_completed,
    handle_execution_failed,
    poll_once,
)
from event_scheduler.utils import load_sql


TEST_SQL = Path(__file__).parent / "sql"


def sql(name):
    return (TEST_SQL / f"{name}.sql").read_text()


@contextmanager
def transaction():
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            yield conn, cur


def query(name, params=None):
    with transaction() as (_, cur):
        cur.execute(sql(name), params)
        return cur.fetchall() if cur.description else None


@pytest.fixture(autouse=True)
def clean_database():
    # Never run tests against a shared or production DB
    assert __import__("os").environ.get("SCHEDULER_TEST_DB") == "1", (
        "Set SCHEDULER_TEST_DB=1 only for a disposable test database"
    )
    query("reset")
    yield
    query("reset")


def graph(*edges, nodes=()):
    names = set(nodes)
    for parent, child in edges:
        names.update((parent, child))
    ids = {name: uuid4() for name in sorted(names)}
    with transaction() as (_, cur):
        for name, job_id in ids.items():
            cur.execute(sql("insert_job"), {"job_id": job_id, "name": name})
        for parent, child in edges:
            cur.execute(sql("insert_dependency"), {
                "upstream": ids[parent], "downstream": ids[child]
            })
    return ids


def execution(job_id, status="QUEUED", event_id=None):
    run_id = uuid4()
    event_id = event_id or uuid4()
    query("insert_execution", {
        "run_id": run_id, "job_id": job_id,
        "event_id": event_id, "status": status,
    })
    return run_id


def dispatch(run_id):
    with transaction() as (_, cur):
        handle_dispatch_requested(cur, run_id)


def completed(run_id):
    with transaction() as (_, cur):
        handle_execution_completed(cur, run_id)


def failed(run_id):
    with transaction() as (_, cur):
        handle_execution_failed(cur, run_id)


def status(run_id):
    return next(r["status"] for r in query("read_executions") if r["run_id"] == run_id)


def executions(job_id=None):
    rows = query("read_executions")
    return [r for r in rows if job_id is None or r["job_id"] == job_id]


def events(kind=None, run_id=None):
    rows = query("read_events")
    return [r for r in rows if (kind is None or r["event_type"] == kind)
            and (run_id is None or r["run_id"] == run_id)]


def outbox(run_id=None):
    rows = query("read_outbox")
    return [r for r in rows if run_id is None or r["execution_id"] == run_id]


def request(job_id, event_id=None):
    return run_job(job_id, RunRequest(event_id=event_id or uuid4()))


def assert_active_not_conflicting(edges):
    """Independent graph invariant, not using scheduling eligibility SQL"""
    active = {r["job_id"] for r in executions()
              if r["status"] in ("DISPATCHING", "RUNNING")}
    children = {}
    for parent, child in edges:
        children.setdefault(parent, set()).add(child)
    for parent in active:
        frontier, seen = list(children.get(parent, [])), set()
        while frontier:
            child = frontier.pop()
            if child in seen:
                continue
            seen.add(child)
            assert child not in active, "Active ancestor and descendant overlap"
            frontier.extend(children.get(child, []))


# --- API: run requests ---

def test_run_creates_queued_execution_and_event():
    ids = graph(nodes=("A",))
    response = request(ids["A"])
    assert status(response["run_id"]) == "QUEUED"
    assert len(events("DISPATCH_REQUESTED", response["run_id"])) == 1


def test_run_duplicate_event_id_returns_same_run_without_second_event():
    ids = graph(nodes=("A",))
    event_id = uuid4()
    first = request(ids["A"], event_id)
    second = request(ids["A"], event_id)
    assert first["run_id"] == second["run_id"]
    assert len(executions()) == 1
    assert len(events("DISPATCH_REQUESTED")) == 1


def test_run_event_id_reuse_for_other_job_is_409():
    ids = graph(nodes=("A", "B"))
    event_id = uuid4()
    request(ids["A"], event_id)
    with pytest.raises(HTTPException) as exc:
        request(ids["B"], event_id)
    assert exc.value.status_code == 409
    assert len(executions()) == 1


def test_run_unknown_job_rolls_back_without_event():
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        request(uuid4())
    assert executions() == []
    assert events() == []


# --- API: completion and failure callbacks ---

@pytest.mark.parametrize("terminal,callback,kind", [
    ("COMPLETED", complete_execution, "EXECUTION_COMPLETED"),
    ("FAILED", fail_execution, "EXECUTION_FAILED"),
])
def test_callback_changes_running_state_and_creates_event(terminal, callback, kind):
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"], "RUNNING")
    callback(run_id)
    assert status(run_id) == terminal
    assert len(events(kind, run_id)) == 1


@pytest.mark.parametrize("terminal,callback,kind", [
    ("COMPLETED", complete_execution, "EXECUTION_COMPLETED"),
    ("FAILED", fail_execution, "EXECUTION_FAILED"),
])
def test_callback_duplicate_is_idempotent(terminal, callback, kind):
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"], "RUNNING")
    callback(run_id)
    callback(run_id)
    assert len(events(kind, run_id)) == 1


@pytest.mark.parametrize("callback", [complete_execution, fail_execution])
def test_callback_unknown_run_returns_404(callback):
    with pytest.raises(HTTPException) as exc:
        callback(uuid4())
    assert exc.value.status_code == 404


@pytest.mark.parametrize("callback", [complete_execution, fail_execution])
def test_callback_rejects_queued_execution(callback):
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"])
    with pytest.raises(HTTPException) as exc:
        callback(run_id)
    assert exc.value.status_code == 409
    assert status(run_id) == "QUEUED"
    assert events() == []


def test_completed_execution_cannot_subsequently_fail():
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"], "RUNNING")
    complete_execution(run_id)
    with pytest.raises(HTTPException) as exc:
        fail_execution(run_id)
    assert exc.value.status_code == 409
    assert status(run_id) == "COMPLETED"


def test_failed_execution_cannot_subsequently_complete():
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"], "RUNNING")
    fail_execution(run_id)
    with pytest.raises(HTTPException) as exc:
        complete_execution(run_id)
    assert exc.value.status_code == 409
    assert status(run_id) == "FAILED"


# --- Event poller ---

def test_poll_empty_queue_returns_false():
    graph(nodes=("A",))
    assert poll_once() is False


def test_poll_dispatch_event_reserves_and_acknowledges():
    ids = graph(nodes=("A",))
    run_id = request(ids["A"])["run_id"]
    assert poll_once() is True
    assert status(run_id) == "DISPATCHING"
    assert len(outbox(run_id)) == 1
    assert events("DISPATCH_REQUESTED", run_id)[0]["processed_at"] is not None


def test_poll_completion_event_creates_downstream_request():
    ids = graph(("A", "G"))
    run_id = execution(ids["A"], "RUNNING")
    complete_execution(run_id)
    assert poll_once() is True
    assert len(executions(ids["G"])) == 1
    assert executions(ids["G"])[0]["status"] == "QUEUED"


def test_poll_failure_event_wakes_blocked_execution():
    ids = graph(("A", "G"))
    blocked = execution(ids["A"], "QUEUED")
    running = execution(ids["G"], "RUNNING")
    fail_execution(running)
    assert poll_once() is True
    assert events("DISPATCH_REQUESTED", blocked)


def test_poll_unknown_event_does_not_acknowledge():
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"])
    query("insert_bad_event", {"run_id": run_id})
    with pytest.raises(ValueError):
        poll_once()
    assert events()[0]["processed_at"] is None


def test_two_pollers_skip_locked_same_queue_event():
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"])
    query("insert_event", {"run_id": run_id, "event_type": "DISPATCH_REQUESTED"})
    with transaction() as (_, c1), transaction() as (_, c2):
        c1.execute(load_sql("get_next_event.sql"))
        assert c1.fetchone() is not None
        c2.execute(load_sql("get_next_event.sql"))
        assert c2.fetchone() is None


def test_poll_unknown_event_rolls_back_handler_work_and_ack():
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"])
    query("insert_bad_event", {"run_id": run_id})
    with pytest.raises(ValueError):
        poll_once()
    assert len(executions()) == 1
    assert len(events()) == 1
    assert events()[0]["processed_at"] is None


# --- Downstream request creation and coalescing ---

def test_completion_queues_immediate_downstream():
    ids = graph(("A", "G"))
    completed(execution(ids["A"], "COMPLETED"))
    assert len(executions(ids["G"])) == 1
    assert events("DISPATCH_REQUESTED", executions(ids["G"])[0]["run_id"])


def test_completion_queues_multiple_children():
    ids = graph(("A", "B"), ("A", "C"))
    completed(execution(ids["A"], "COMPLETED"))
    assert len(executions(ids["B"])) == 1
    assert len(executions(ids["C"])) == 1


@pytest.mark.parametrize("pending_status", ["QUEUED", "DISPATCHING"])
def test_completion_coalesces_existing_pending_downstream(pending_status):
    ids = graph(("A", "G"))
    execution(ids["G"], pending_status)
    completed(execution(ids["A"], "COMPLETED"))
    assert len(executions(ids["G"])) == 1


def test_completion_of_upstream_queues_new_run_if_downstream_running():
    ids = graph(("A", "G"))
    execution(ids["G"], "RUNNING")
    completed(execution(ids["A"], "COMPLETED"))
    assert sorted(r["status"] for r in executions(ids["G"])) == ["QUEUED", "RUNNING"]


def test_replaying_same_completion_does_not_generate_second_run():
    ids = graph(("A", "G"))
    run_id = execution(ids["A"], "COMPLETED")
    completed(run_id)
    completed(run_id)
    assert len(executions(ids["G"])) == 1


def test_completion_of_leaf_wakes_queued_upstream():
    ids = graph(("A", "G"))
    queued_a = execution(ids["A"])
    completed(execution(ids["G"], "COMPLETED"))
    assert events("DISPATCH_REQUESTED", queued_a)


def test_failure_wakes_queued_descendant():
    ids = graph(("A", "B"), ("B", "G"))
    queued_g = execution(ids["G"])
    failed(execution(ids["A"], "FAILED"))
    assert events("DISPATCH_REQUESTED", queued_g)


def test_completion_wakes_transitively_related_queued_job():
    ids = graph(("A", "B"), ("B", "C"), ("C", "G"))
    queued_a = execution(ids["A"])
    completed(execution(ids["G"], "COMPLETED"))
    assert events("DISPATCH_REQUESTED", queued_a)


def test_completion_does_not_wake_disconnected_graph():
    ids = graph(("A", "G"), ("X", "Y"))
    queued_x = execution(ids["X"])
    completed(execution(ids["G"], "COMPLETED"))
    assert events("DISPATCH_REQUESTED", queued_x) == []


# --- Dispatch correctness ---

def test_dispatch_eligible_execution_creates_one_outbox_command():
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"])
    dispatch(run_id)
    assert status(run_id) == "DISPATCHING"
    assert len(outbox(run_id)) == 1


def test_dispatch_duplicate_event_does_not_reserve_twice():
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"])
    dispatch(run_id)
    dispatch(run_id)
    assert len(outbox(run_id)) == 1


@pytest.mark.parametrize("active", ["DISPATCHING", "RUNNING"])
def test_dispatch_blocks_when_same_job_already_active(active):
    ids = graph(nodes=("A",))
    execution(ids["A"], active)
    queued = execution(ids["A"])
    dispatch(queued)
    assert status(queued) == "QUEUED"
    assert outbox(queued) == []


@pytest.mark.parametrize("active_job,queued_job", [
    ("A", "B"), ("B", "A"), ("A", "G"), ("G", "A"),
])
def test_linear_chain_blocks_any_ancestor_descendant(active_job, queued_job):
    ids = graph(("A", "B"), ("B", "G"))
    execution(ids[active_job], "RUNNING")
    queued = execution(ids[queued_job])
    dispatch(queued)
    assert status(queued) == "QUEUED"
    assert outbox(queued) == []


def test_transitive_conflict_over_four_edge_chain():
    ids = graph(("A", "B"), ("B", "C"), ("C", "D"), ("D", "G"))
    execution(ids["A"], "RUNNING")
    queued = execution(ids["G"])
    dispatch(queued)
    assert status(queued) == "QUEUED"


def test_fanin_siblings_can_dispatch_concurrently():
    ids = graph(("A", "G"), ("B", "G"))
    a, b = execution(ids["A"]), execution(ids["B"])
    dispatch(a)
    dispatch(b)
    assert status(a) == status(b) == "DISPATCHING"
    assert_active_not_conflicting([(ids["A"], ids["G"]), (ids["B"], ids["G"])])


def test_diamond_siblings_can_dispatch_concurrently():
    ids = graph(("A", "B"), ("A", "C"), ("B", "G"), ("C", "G"))
    b, c = execution(ids["B"]), execution(ids["C"])
    dispatch(b)
    dispatch(c)
    assert status(b) == status(c) == "DISPATCHING"


def test_asymmetric_graph_allows_A_C_and_B_C_but_blocks_A_B():
    ids = graph(("A", "B"), ("B", "G"), ("C", "G"))
    a, b, c = (execution(ids[name]) for name in ("A", "B", "C"))
    dispatch(a)
    dispatch(c)
    dispatch(b)
    assert status(a) == status(c) == "DISPATCHING"
    assert status(b) == "QUEUED"


def test_asymmetric_graph_allows_B_and_C():
    ids = graph(("A", "B"), ("B", "G"), ("C", "G"))
    b, c = execution(ids["B"]), execution(ids["C"])
    dispatch(b)
    dispatch(c)
    assert status(b) == status(c) == "DISPATCHING"


def test_unrelated_graphs_can_both_dispatch():
    ids = graph(("A", "G"), ("X", "Y"))
    a, x = execution(ids["A"]), execution(ids["X"])
    dispatch(a)
    dispatch(x)
    assert status(a) == status(x) == "DISPATCHING"


def test_stale_dispatch_event_does_nothing():
    ids = graph(nodes=("A",))
    for state in ("DISPATCHING", "RUNNING", "COMPLETED", "FAILED"):
        run_id = execution(ids["A"], state)
        dispatch(run_id)
        assert status(run_id) == state
        assert outbox(run_id) == []


def test_competing_wakeups_never_dispatch_both_A_and_G():
    ids = graph(("A", "B"), ("B", "G"))
    a, g = execution(ids["A"]), execution(ids["G"])
    dispatch(a)
    dispatch(g)
    assert status(a) == "DISPATCHING"
    assert status(g) == "QUEUED"


# --- Manually interleaved independent PostgreSQL transactions ---

def test_second_scheduler_cannot_lock_conflicting_graph_until_first_commits():
    ids = graph(("A", "B"), ("B", "G"))
    a, b = execution(ids["A"]), execution(ids["B"])
    with transaction() as (tx1, c1), transaction() as (tx2, c2):
        c1.execute(load_sql("lock_dependency_graph.sql"), {"job_id": ids["A"]})
        c1.execute(load_sql("has_active_related_execution.sql"), {"job_id": ids["A"]})
        assert c1.fetchone()["blocked"] is False
        c2.execute(sql("lock_timeout"))
        with pytest.raises(psycopg.errors.LockNotAvailable):
            c2.execute(load_sql("lock_dependency_graph.sql"), {"job_id": ids["B"]})
        tx2.rollback()  # lock timeout aborts tx2, so clear it
        c1.execute(load_sql("reserve_execution_for_dispatch.sql"), {"run_id": a})
        tx1.commit()
        c2.execute(load_sql("lock_dependency_graph.sql"), {"job_id": ids["B"]})
        c2.execute(load_sql("has_active_related_execution.sql"), {"job_id": ids["B"]})
        assert c2.fetchone()["blocked"] is True
    assert status(b) == "QUEUED"
    assert len(outbox(a)) == 1


def test_rollback_of_first_reservation_does_not_block_second():
    ids = graph(("A", "B"))
    a, b = execution(ids["A"]), execution(ids["B"])
    with transaction() as (tx1, c1):
        c1.execute(load_sql("lock_dependency_graph.sql"), {"job_id": ids["A"]})
        c1.execute(load_sql("reserve_execution_for_dispatch.sql"), {"run_id": a})
        tx1.rollback()
    dispatch(b)
    assert status(a) == "QUEUED"
    assert status(b) == "DISPATCHING"
    assert outbox(a) == []


def test_two_completion_requests_coalesce_one_pending_downstream():
    ids = graph(("A", "G"), ("B", "G"))
    a, b = execution(ids["A"], "COMPLETED"), execution(ids["B"], "COMPLETED")
    # First completion holds G's lock while creating its pending execution.
    with transaction() as (tx1, c1), transaction() as (tx2, c2):
        c1.execute(load_sql("lock_downstream_jobs.sql"), {"job_ids": [ids["G"]]})
        c2.execute(sql("lock_timeout"))
        with pytest.raises(psycopg.errors.LockNotAvailable):
            c2.execute(load_sql("lock_downstream_jobs.sql"), {"job_ids": [ids["G"]]})
        tx2.rollback()
        # Actual completion handler uses the same locking protocol.
        # Commit the lock holder before invoking both handlers in order.
        tx1.commit()
    completed(a)
    completed(b)
    assert len(executions(ids["G"])) == 1


def test_uncommitted_completion_is_not_mistaken_for_committed_completion():
    ids = graph(("A", "G"))
    g = execution(ids["G"], "RUNNING")
    a = execution(ids["A"], "QUEUED")
    with transaction() as (tx1, c1):
        c1.execute(sql("set_status"), {"status": "COMPLETED", "run_id": g})
        # tx1 has not committed. Another transaction must still see G active.
        with transaction() as (tx2, c2):
            c2.execute(load_sql("has_active_related_execution.sql"), {"job_id": ids["A"]})
            assert c2.fetchone()["blocked"] is True
            tx2.rollback()
        tx1.rollback()
    assert status(g) == "RUNNING"
    assert status(a) == "QUEUED"


def test_sibling_reservation_does_not_make_other_sibling_ineligible():
    ids = graph(("A", "G"), ("B", "G"))
    a, b = execution(ids["A"]), execution(ids["B"])
    with transaction() as (tx1, c1):
        c1.execute(load_sql("lock_dependency_graph.sql"), {"job_id": ids["A"]})
        c1.execute(load_sql("reserve_execution_for_dispatch.sql"), {"run_id": a})
        tx1.commit()
    dispatch(b)
    assert status(a) == status(b) == "DISPATCHING"


def test_multiple_dispatch_events_for_one_run_create_one_outbox_record():
    ids = graph(nodes=("A",))
    run_id = execution(ids["A"])
    for _ in range(2):
        query("insert_event", {"run_id": run_id, "event_type": "DISPATCH_REQUESTED"})
    assert poll_once() is True
    assert poll_once() is True
    assert status(run_id) == "DISPATCHING"
    assert len(outbox(run_id)) == 1
    assert all(e["processed_at"] is not None for e in events())

# -------------------------------------------------------- 
#   Test the isolation level guarantees from DBase...we 
#   do a ton of work based on the fact we can guarantee
#   READ COMMITTED, and REPEATABLE READ snapshot semantics
#   might screw some things up
# -------------------------------------------------------- 

def test_dispatch_observes_concurrent_commit():
    """
    Verify that our scheduler's configured transaction isolation level
    preserves correct dispatch behavior across concurrent transactions.

    The scheduler serializes dispatch decisions by acquiring FOR UPDATE
    locks on the connected dependency graph in the jobs table.

    However, execution states are stored separately in job_executions.
    Locking jobs does not automatically refresh a transaction's snapshot
    of job_executions.

    Consider two dependent jobs:

        A -> B

    Both executions initially have status QUEUED.

    We deliberately force this transaction interleaving:

        T1: Acquire graph locks and reserve A as DISPATCHING.
            Keep the transaction open without committing.

        T2: Begin a separate transaction and read A's execution.
            Since T1 has not committed, A still appears QUEUED.
            This establishes T2's transaction snapshot.

        T1: Commit A's DISPATCHING state and release graph locks.

        T2: Attempt to dispatch B within its original transaction.
            Acquire graph locks and recheck execution eligibility.

    Under READ COMMITTED:
        T2's eligibility query receives a fresh snapshot and observes
        A as DISPATCHING. B must remain QUEUED.

    Under REPEATABLE READ:
        T2 retains its earlier snapshot of job_executions and may
        incorrectly conclude that B is eligible to dispatch.

    This test intentionally uses the isolation level configured by
    get_connection(), rather than overriding it.

    If someone changes SERVICE_ISOLATION_LEVEL to REPEATABLE_READ,
    this test should expose the resulting scheduling regression.

    The invariant is that dependent jobs must never both become
    DISPATCHING or RUNNING concurrently.
    """

    ids = graph(("A", "B"))

    run_a = execution(ids["A"], "QUEUED")
    run_b = execution(ids["B"], "QUEUED")

    # 
    with transaction() as (tx1, c1), transaction() as (tx2, c2):

        # T1 reserves A but does not commit.
        handle_dispatch_requested(c1, run_a)

        # T2 establishes its snapshot before T1 commits.
        c2.execute(
            load_sql("get_execution.sql"),
            {"run_id": run_a},
        )
        assert c2.fetchone()["status"] == "QUEUED"

        # T1 commits A's reservation and releases its graph locks.
        tx1.commit()

        # T2 must observe A's newly committed DISPATCHING state.
        handle_dispatch_requested(c2, run_b)

        c2.execute(
            load_sql("get_execution.sql"),
            {"run_id": run_b},
        )
        assert c2.fetchone()["status"] == "QUEUED"