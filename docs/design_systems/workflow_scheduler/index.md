---
layout: technical
title: Workflow Scheduler
category: Design Systems
difficulty: Advanced
description: Complete Workflow Scheduler Design
show_back_link: true
---

# Workflow Scheduler
A workflow scheduler will handle all scheduling, context checking, and historization of job runs. It's a further extension of Airflow which simply starts jobs based on Cron Schedules, where a scheduler must also check on execution environment state, downstream dependencies (also done by Airflow), and other services like retries and notifications. Truthfully, a lot of this can be a wrapper on top of a service like Airflow, because cron scheduling, historization, and upstream DAG checking is all completed by Airflow without us having to re-write it

## Problem Description
This problem is further focused on ML workflow scheduling, but realistically there's no difference from a "model retraining job" and "batch ETL"

- **Requirements**:
    - 1M scheduled jobs/day
    - Jobs may run from seconds to hours
    - Eventual consistency acceptable
    - Jobs must not be “lost”
    - System should survive worker/node failures
- **Support**:
    - retries
    - priorities
    - dependencies (DAGs)
    - recurring schedules
    - cron/recurring jobs
    - priority queues
    - DAG dependencies
    - retries
    - leases/heartbeats for worker failure
    - durable job state    
- **Uses**:
    - nightly feature generation
    - embedding backfills
    - model retraining jobs
    - Spark / Ray / containerized workloads
- **Assume**:
    - Workers already exist and can run Spark/Ray/container jobs.
    - Scheduler decides what should run, when, and where to enqueue it.
    - Job execution details are abstracted behind a worker API.


## High Level
The scheduler should be the control plane. Workers should be relatively dumb:
- claim job
- execute job
- heartbeat while running
- report success/failure

### High Level Numbers / Restatement:
- 1M jobs per day can be handled by a single node, and to ensure some sort of availability and fault tolerance we can ensure all job schedules, job runs, and state are written to a database. 
  - The key design of which database depends on historization and logging, and in most cases we want to keep a history so we need to keep all state stored for 3-6 months, which means 6 months * 30 days * 1M jobs = 180,000,000 job run records over 6 months. With the correct database instance with memory this could truly be handled by a single node application writing to a single node disk
- Job schedules, DAGs, requirements, and other attributes should also be stored, and these may be on the order of thousands to tens of thousands 
  - These are the main focus of the application - how to prioritize jobs to run, how to check if the environment is ready for them, and tracking downstream dependencies / state.
  - Some things to think about are 
    - Required infra metrics - are there currently enough IP's / nodes to support a jobs workload? This means we need to have a way to call on current infra metrics / monitors
    - DAGs - how to store dependencies, ID's, and ensure these can be updated and worked through? If there is a high priority jobX that's a downstream dependency of jobY that's also planned to run that night, how to schedule those?
    - Retries and control planes - ensuring jobs are done before scheduling their downstream counterparts, acting as a highly available heartbeat service for josb to report back to 
      - Being a control plane means we need to have higher availability than mentioned above, and so at this point we'd mostly wnt multiple scheduler workers with a single node database still
      - If we need to store metrics from heartbeats, we may change our database. This comes from converation

Overall, we are looking to store all job information, state, and requirements in a local database, or databases, which can most likely handle the scale of history and job information for fault tolerance. There will be 2 main splits of the scheduler which are prioritizing / scheduling jobs, and acting as a control plane for running jobs - we'll recommend to split these into 2 concrete API's / services, because only the job scheduler needs access to state, the control plane workers really just need to liaison with workers and then report back to scheduler

### Core Services / Infra:
- Scheduler
- Control Plane
- Highly available relational databsae (Postgres) or something with some large enough memory behind it

- Control Plane:
  - API's `startJob()`, `pingWorker()`, `endJob()`, `getState()`
    - These are called by scheduler / itself 
  - The control plane is typically called by the scheduler to start a job, with a certain input size, and a number of nodes to utilize. It interacts with some service to start nodes, virtualize enviornments, etc and we are considering that all solved. The control plane can essentially be told to "start JobX with 8 workers in VPC1, with a heartbeat of 1 minute", which will start the job and track heartbeats from the monitor. If the heartbeats ever fail outside of some interval, the control plane reports back to scheduler the job failed 
  - Furthermore, the control plane can be told to end a job, it can ask the current state which returns runtime total information, and can be explicitly told to ping a worker. All of this is just information held in disk on each node as a BTree or some disk based structure, and so if these nodes fail a new node can be stood up and continue the work baed on disk access 
    - We are saying to use a production grade disk based DB like RocksDB instead of a whole new control plane DB as we only need to store ephemeral information about jobs during their running, and then once a job finishes we return the sum information back to the scheduler and can delete it from local memory

- Scheduler 
  - Scheduler is broken up into multiple workers / replicas, and has a single Postgres database for storing all of the job requirements, DAG information, etc 
  - The scheduler needs some sort of priority queue of work to take on and schedule, and there are 2 main options here:
    - Hold a priority queue in a table in Postgres utilizing ordered table structures / indexes 
    - Use another service that the scheduler interacts with to prioritize calls
    - Essentially, there should be background processes on the scheduler to check what new items need to be scheduled that haven't been scheduled based on recurring jobs, or if the scheduler receives an ad-hoc "run Job X at time Y" it can post this to the priority queue / insert into table 
  - The scheduler is then responsible for draining this priority queue as each job's time comes. Priority is based on time to complete, and so jobs at the front need to run sooner than any job behind it.
    - We could schedule things by expected completion time, but there isn't clear information. At this time if there's a job scheduled at t that takes 1 minute and a job at t + 1 that takes 2 hours, we will wait to schedule the first t before finding t + 1, we can cover smarter scheduling later 
  - For each new job it receives, it needs to check on that job's requirements and DAG to ensure all upstream jobs are completed. Comlpetion of these jobs should be made clear on what timeframe it needs to have run on before this job can start - if an upstream node only has had to complete in the last month for this job to run, or if it has to have ran in the last minute, that needs to be made clear. 
    - We can query our historic database of job runs to check when each upstream job was last completed, and if all requirements are set we remove it from the queue, schedule it to the control plane, and once acked by control plane we ack the queue 
    - On job failure, we simply place the job back into the priority queue based on some retry information such as immediate, non-immediate, etc information and timelines submitted in job information 
  - If a job is set to schedule, but the infra currently isn't available for it (not enough IP's), or upstream jobs are still running, we either notify the stakeholder as a failure or we place it back into queue as a retry based on job submittal information. The action taken must be specified by stakeholder 

Postgres tables:
- Job 
  - jobId
  - dagId 
  - isCron
  - cronSchedule
  - heartbeatInterval
  - isRetry
  - retryInterval
  - stakeholderEmail
  - isPoll
  - Indexes:
    - jobId
    - 
- DAG
  - dagId
  - nodeDependencies [jobId -> jobId]
- JobHistory
  - jobSequence (monotonic increasing ID)
  - historyId [jobId + jobSequence]
  - dateTimeStart
  - dateTimeEnd
  - state
- JobFuture
  - jobId
  - toStart
  - Indexes:
    - BTree Index on toStart 

Typical Flow:
- JobFuture table is our priotity queue, it's indexed by toStart so we can always see next relevant job quickly 
  - This is saturated by a background task looping over job futures and last ran 
- Scheduler brings jobs from JobFuture into local priority queue, and once time reaches latest it pops it, ensures requireemnts, and calls Control Plane `runJob()`, places a new row in JobHistory, and then continues on
  - If job requirements fail, places back into JobFuture if `isRetry` based on interval, or simlpy emails stakeholder
- Control plane worker starts the job, and will continuously poll the job if `isPoll` based on heartbeat, otherwise it will wait for job to send it a ping 
  - If heartbeat ever out of sync or lost, ping worker, if no reply then tell Scheduler Job failed


## Implementation Details / Follow Ups

### SQL Tables
***Job Table*** - this just needs to store the actual job definitions and cron schedules

This table is updated by workflow submissions, and carries out the job metadata, upstream dependencies, job tags, etc
```sql
CREATE TABLE Job (
    job_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    cron_expr TEXT NOT NULL, -- e.g. '0 5 * * *'
    is_active BOOLEAN DEFAULT TRUE,
    last_scheduled_at TIMESTAMP, -- last time this job was scheduled
    -- other job metadata
);

CREATE INDEX idx_job_active ON Job (is_active);
```

***JobFuture Table*** is essentially acting as a priority queue, We are choosing to avoid a `dispatched` status, and instead use transactional outbox pattern. This job is created via a background process described in [saturating `JobFuture` table](#saturating-jobfuture)

```sql
CREATE TABLE JobFuture (
    job_future_id SERIAL PRIMARY KEY,
    job_id INT NOT NULL REFERENCES Job(job_id),
    to_start TIMESTAMP NOT NULL, -- when to run
    status VARCHAR(20) DEFAULT 'pending', -- pending, running, done, failed
    -- other fields as needed
);

CREATE INDEX idx_jobfuture_to_start ON JobFuture (to_start, status);
```

Lastly we use the [table polling transactional outbox pattern](/docs/architecture_components/messaging/index.md#transactional-outbox) so that anytime a job is popped from `JobFuture` for processing, and the transaction there commits, we can be absolutely sure it's sent to a downstream job to start before being considered "dispatched"

```sql
CREATE TABLE Outbox (
    outbox_id SERIAL PRIMARY KEY,
    job_future_id INT NOT NULL REFERENCES JobFuture(job_future_id),
    payload JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed BOOLEAN DEFAULT FALSE
);

CREATE INDEX idx_outbox_processed ON Outbox (processed, created_at);
```

### Evaluating Cron Expressions
Polling the `Job` table and checking Cron Expressions is an $O(N)$ operation - you loop through everything and see if it's ready to go. There's a potentially better alternative where on each initial job submission you post the first `JobFuture` into the priority queue with whatever the next cron schedule would be, and then during popping from `JobFuture` you re-query the `Job` table to place the next schedule, but this means that we only have 1 instance of a job at any time in `JobFuture`. If there's ever a job that needs to run every minute or something similar, we might want to place multiple `JobFuture` into it, and in that scenario, during each `JobFuture` expression, we'd need to query the last sent `JobFuture` for that job and then evaluate the next cron expression afterwards

Altogether, the difference is "do I query the entire Job table wiht a background process" or "lazily push the next schedule during the popping of each current job in `JobFuture`"

### Saturating JobFuture
Using a [BTree](/docs/architecture_components/databases%20&%20storage/Disk%20Based/BTREE/index.md) as a [priority queue](/docs/dsa/5.%20heap%20&%20priority%20queue/index.md) can be entirely done via a relational database for ***low to moderate data volume*** systems where we desire strong durability and potential guarantees on transaction semantics using an [tranasction outbox](/docs/architecture_components/messaging/index.md#transactional-outbox) 

Once there are jobs pulled from `Job` table with their cron expressions materialized, we push them into the `JobFuture` table, which is indexed by `to_start, status` ensuring that the latest job `to_start` is available to quickly query. Insertion is $O(\log M)$, where $M$ is the number of jobs stored in it, since we need to update the BTree index, but that allows for querying and popping of the next job to also be $O(\log M)$

```sql
-- Insert due jobs into JobFuture (idempotent insert)
INSERT INTO JobFuture (job_id, to_start)
SELECT :job_id, :to_start
WHERE NOT EXISTS (
  SELECT 1 FROM JobFuture WHERE job_id = :job_id AND to_start = :to_start
);
```

### Saturating Outbox
Polling the `JobFuture` table to find a job is $O(\log M + K)$ where $K$ is the number of jobs to run. The job polling the `JobFuture` table and pushing into the outbox can be the [message relay](#message-relay) service below - that's completely fine

```sql
SELECT * 
FROM JobFuture
WHERE to_start <= NOW() + INTERVAL 'X minutes'
FOR UPDATE SKIP LOCKED
ORDER BY to_start 
LIMIT K;
```

When a job is pulled from `JobFuture`, a transaction is started on that `job_id`, and in that same transcation we move the job into the `Outbox` table - the actual movement should be $O(\log M)$ to pop from `JobFuture`, and $O(1)$ to push into the `Outbox` table

```sql
-- Atomically move job from JobFuture to Outbox
WITH next_job AS (
  DELETE FROM JobFuture
  WHERE job_future_id = (
    SELECT job_future_id FROM JobFuture
    WHERE status = 'pending'
    AND to_start <= NOW()
    ORDER BY to_start
    FOR UPDATE SKIP LOCKED
    LIMIT 1
  )
  RETURNING job_future_id, job_id, to_start
)
INSERT INTO Outbox (job_future_id, payload)
SELECT job_future_id, jsonb_build_object('job_id', job_id, 'to_start', to_start)
FROM next_job;
```

### Message Relay
A message relay service needs to poll the `JobFuture` table / utbox / both, etc and select unprocessed `Outbox` messages and send them to the actual control plane workers to start. We don't need a queue or anything inbetween, because if something fails or isn't acked we just have the message relay wait!

### Transaction Flow
- Cron Poller
    - Begin transaction
    - For each job that should run in the next window, insert a row into `JobFuture`
    - Update `last_scheduled_at` column in `Job` table
    - Commit
- `JobFuture` to `Outbox` 
    - Begin transaction
    - Pop the next pending job from `JobFuture` (skipping locked)
        - Set the status to `running`
    - Insert a message into `Outbox`
    - Commit
- Message Relay
    - Get
        - Begin a transaction
        - Select unprocessed `Outbox` messages (skipping locked)
        - Mark as being processed
        - Commit
    - Send
        - Send the message to the external service
        - After delivery, mark the messages as processed in a new transaction
        - ***This is where a Send Transaction can fail, and we need a background job that would clean up outbox and potentially resend the message*** - this is exactly where this architecture turns into "at least once" semantics for job deployment

## Further Optimizations
There are even more things we can do to pump up Postgres throughput and latency

### Indexing On Ready and Batching
Creating a further index on only the `status = ready` rows, and potentially in the future partitioning by time would allow a better set of these rows to be read on each call, and batching allows us to in bulk process and remove rows from `JobFuture`

```sql
CREATE INDEX job_future_ready_idx
ON job_future (run_at, priority, id)
WHERE state = 'ready';

WITH claimed AS (
  SELECT id
  FROM job_future
  WHERE state = 'ready'
    AND run_at <= now()
  ORDER BY run_at, priority, id
  LIMIT 100
  FOR UPDATE SKIP LOCKED
),
updated AS (
  UPDATE job_future jf
  SET state = 'dispatched',
      lease_expires_at = now() + interval '30 seconds'
  FROM claimed
  WHERE jf.id = claimed.id
  RETURNING jf.id, jf.job_id, jf.run_at
)
INSERT INTO outbox (job_future_id, payload)
SELECT id, jsonb_build_object('job_id', job_id, 'run_at', run_at)
FROM updated;
```

The above design removes a number of jobs from `JobFuture` and batches together workloads into `Outbox` in a single transaction

### Redis Priority Queue
In the above requirements we have strong durability and eventual consistency, so Postgres is still the right answer IMO, but if we needed to get into a "higher performance" priority queue then [Redis ZSets](/docs/architecture_components/databases%20&%20storage/Redis/ZSETS.md#min-heap) can be used to create a Min Heap style data structure, and utilizing Lua Claims helps on the outbox pattern semantics 




# Another Workflow Scheduler

Going to try and setup a real world implementation of a lightweight version of this based on a typical data engineering teams problem. A typical problem seen is that there are many upstream jobs that run before a global job, however those upstream jobs aren't always triggered in one single batch. This happens a lot when multiple upstream jobs write to a global parquet table in different partitions, and after the initial write there is some global ranking / process that needs to run over the entire table. If you blatantly run the G process for each of them there's a few issues:
- We recompute G many times, mostly unnecessarily
- There are concurrency issues 
    - t=0 U1 starts
    - t=2 U1 finishes
    - t=3 G starts
    - t=4 U2 starts
    - t=5 U2 finishes
    - t=6 G tries to finish, but it's delta version is older than the last committed one (from U2), so it fails with `ConcurrentException`

```
U1 -- 
     |
U2 --  --> G
     |
U3 --
```

In the above example U1 may get triggered once a day, U2 may get triggered once a week, and U3 on an ad-hoc fashion. The typical way to handle this would be put all of them in an airflow DAG, and start the DAG when any number of these needs to be started. The issue there is on the 7th day when both U1 and U2 are started, if they come at different times, like 8 and 8:01, then the global job runs twice

![Workflow Scheduler Excalidraw](/img/workflow_scheduler_excalidraw.png)

## Initial Thoughts
The biggest issue with this is making it durable. Hosting an API that does topo sort in memory is fine, but it'll eventually die and then we're stuck - it needs to be durable. That usually means a database, and from that working with a database means storing this information efficiently so we can utilize transactions with potentially hundreds of consumers polling it to schedule jobs.

This should be event driven in the sense that the only jobs we check are based on upstream jobs that we completed / new triggers. We shouldn't be evaluating entire dependency graphs every single time. This allows us to keep the checks to hundreds / thousands (proportional to the number of jobs) and not $O(V)$ - we don't check every job (node) every single time. 

# Problem Statement
There needs to be a way to efficiently handle upstream and global job execution based on dependencies:
- All upstream jobs will need a global job to run after them
- A global job has 1:M upstream jobs
- ***If multiple upstream jobs overlap, they should only run their shared global job once all have finished***
- During a global job run, upstream jobs should wait
- No upstream or downstream jobs could be running at the same time as this one, but parallel (same level) jobs could run

These jobs need to be queue'd up, dispatched, and sent for execution by a service or open source tooling configuration such as Airflow / Prefect

### Airflow Try
Airflow initially looks promising, there are branches, some `if-then` logic we could apply as a node, and concurrency controls such as `max_active_runs`

In a perfect world we could setup all of the upstream items as nodes in a DAG and invoke them on some event, and we could continually call upstream nodes to run and they'd get scheduled if others are running

However, Airflow doesn't have a notion of updating a current runs configuration, and will simply just run a job based on whatever configurations it was sent in the initial API call. There's no native way to say "oh you're already running U2, run U1 as well before starting G"

A potential workaround would be having each of the U jobs as independent DAGs, and having them call a separate G DAG upon completion. In that way we can independently start each of the U jobs themselves, and each of them will call G. We can even set `max_active_runs=1` on the G DAG so that at any given time only 1 can be scheduled to run. This won't solve the requirement of having G execute only once based on the upstream jobs, it will simply queue up the G runs serially one after another and we'll be back to running G more times than necessary. Also it doesn't stop upstream jobs from running if G is currently running. Airflow removed `max_queued_runs_per_dag`, so there's no way to setup this architecture, you must either run G many times, or choose to run it just at a specific cadence

## Postgres + API
This just turns into a job scheduler / task scheduler at the end of the day with specific requirements. Most of this just needs to be done with postgres tables / indexes that can efficiently determine if a job can run, along with handling transactions on updating state

Trade U1, U2, and U3 for A, B, and C

![Task Scheduler Setup](/img/task_scheduler_setup.png)

| Situation |Decision |
|------------|---------|
| Request A, nothing running	| Start A |
| Request B, A running	| Start B |
| A finishes, B running	| Queue G |
| B finishes	| G becomes eligible |
| Request C, G running	| Keep C queued |
| G finishes	| Start C |
---------------------------

There should be 4 tables:
- jobs described metadata about jobs
- job_dependencies just has upstream and downstream jobs for an ID
- job_executions has the actual execution metadata about a specific job, along with status
- outbox is the queue of jobs that need to be ran

```sql
jobs
----
job_id
name
execution_config        -- Databricks job ID, parameters, etc.

job_dependencies        -- adjacency list table
----------------
upstream_job_id         -- edge A, B, C
downstream_job_id       -- edge G, G, G

job_executions
--------------
run_id
event_id
job_id
status                 -- QUEUED, RUNNING, COMPLETED, FAILED
lease_expires_at
requested_at
completed_at
workflow_run_id

outbox
------
run_id
execution_id
event_type
processed_at
```


Along with a few components:
- API handler, which just handles new job creation requests, and handles events like job run request
- Scheduler polls the internal postgres queue and decides if a job is ready to run
- Postgres holds state
- Cleanup API / script / etc to go and check expired leases from potentially partitioned jobs that may just be dead / failed

## Handler
The API handler should be the main router that accepts job requests, completion / failures, and handles general database transactions. Specifically, the handler handles **request validity and idempotency**. The handler ensures jobs requested for execution are idempotent (meaning only 1 job queue'd up at a time), along with handling some state transitions

The handler accepts initial job execution request via `run/` (i.e. an S3 file drop event), checks whether that request has already been queued (for idempotency), and, if not, transactionally creates a QUEUED record in `job_executions` and a corresponding outbox entry

The handler also accepts job finish completions, and once received needs to check which upstream jobs can start running

| Endpoint |	Responsibility |
|----------|------------------|
| POST | `/jobs/{id}/run` Request an execution |
| POST | `/executions/{id}/complete` Record completion and schedule downstream jobs |
| POST | `/executions/{id}/failed` Record execution failure |

The execution of any job, be it A, B, or G, needs to be coalesced only if the upstream events are the same. If job A is requested multiple times by the same event, a situation we handle in [failed event before outbox](#failed-event-before-outbox) (basically just idempotent processing), we don't need to re-trigger A. However, if different events need to be handled by job A then we should treat those separately

### Outbox Concurrency
Many jobs can be requested for execution at once, for us to efficiently ensure that we are sending the correct jobs to the outbox we need to check that a specific job:
- Has no upstream / downstream dependencies that are:
  - Being checked
  - Already being executed
- Is not setup for execution / outbox dispatch itself

#### Immediate Upstream / Downstream Locking
We can lock the upstream / downstream rows effectively via:
```sql
-- lock all job ID's that are immediately upstream or downstream
--  of this one
BEGIN;

SELECT job_id
FROM jobs
WHERE job_id IN (
    SELECT upstream_job_id
    FROM job_dependencies
    WHERE downstream_job_id = :job_id

    UNION

    SELECT downstream_job_id
    FROM job_dependencies
    WHERE upstream_job_id = :job_id

    UNION

    SELECT :job_id
)
FOR UPDATE;
```

However, the following would then fail to meet our requirements:
- In `A -> B -> G`
  - `t=0` B starts
  - `t=1` B finishes
  - `t=2` G starts
  - `t=3` A requested execution
  - `t=4` A starts
  - `t=5` G finishes
  - In the above scenario G would have started even though an upstream job is running

To solve for the above we would need to lock and check all `job_id` that are apart of a dependency graph. To do this we'll just use recursive CTE's in postgres to get a list of all job ID's we need to lock. There's a tradeoff we're making here of letting postgres handle the graph traversal instead of a typical DFS in memory, but that's just because our requirements aren't a huge scale. A few thousand jobs and a few thousand traversals per minute are easily handled in postgres and will simplify our architecture
```sql
-- LOCK_DEPENDENCY_GRAPH
BEGIN;

WITH RECURSIVE connected(job_id) AS (
    -- Start with the requested job
    SELECT :job_id

    UNION

    -- Traverse upstream and downstream
    SELECT CASE
        WHEN d.upstream_job_id = c.job_id
            THEN d.downstream_job_id
        ELSE d.upstream_job_id
    END
    FROM connected c
    JOIN job_dependencies d
        ON d.upstream_job_id = c.job_id
        OR d.downstream_job_id = c.job_id
)
SELECT j.job_id
FROM jobs j
JOIN connected c ON j.job_id = c.job_id
ORDER BY j.job_id
FOR UPDATE OF j;

-- Check execution eligibility and reserve the job.

COMMIT;
```

Because there are `FOR UPDATE` and `COMMIT` statements which are separated between some other logic in Python, we need to ensure all of these are ran via the same database connection. Above we're going to lock the rows in `jobs`, check those job ID's against `job_executions` to ensure nothing is running, and then if so we are clear to commit this job to the outbox and update it's status in `job_executions`. The `FOR UPDATE` will wait until all rows are ready for updating, so if another job is being checked in a separate query, it won't return a subset of rows or anything like that. We can add a `NOWAIT` if we want it to immediately return with a failure

```python
with db.transaction() as tx:
    # 1. Acquire row locks using recursive CTE
    tx.execute(LOCK_DEPENDENCY_GRAPH_SQL, job_id)

    # 2. Check execution eligibility via job_executions
    if has_conflicting_executions(tx, job_id):
        return False

    # 3. Reserve execution in job_executions 
    #   and create outbox event
    tx.execute(UPDATE_EXECUTION_SQL, run_id)
    tx.execute(INSERT_OUTBOX_SQL, run_id)

# Transaction commits automatically once we leave the with 
#   statement
# PostgreSQL releases the row locks
```

In part 2 where we need to check `job_executions`, it should be a relatively simple `NOT EXISTS` check with some statuses
```sql
-- CHECK_CONFLICTING_EXECUTIONS
SELECT NOT EXISTS (
    SELECT 1
    FROM job_executions
    WHERE job_id = ANY(:conflicting_job_ids)
      AND status IN ('DISPATCHING', 'RUNNING')
);

-- The below partial index will make this a more efficient
--  query. This'll be a B-Tree index keyed on job_id where it
--  only contains executions in that status. When we update a
--  rows status, postgres will handle B-Tree eviction
-- If we have A active jobs, this tree will be size O(A), not
--  O(J) total jobs. A job lookup in here is O(log A) time complexity
--  and if we check K total jobs, we'll have a total runtime of 
--  O(K log A)
-- Because of this index, and update to the job_executions table
--  will have an O(log A) time complexity because of tree eviction
CREATE INDEX idx_active_executions
ON job_executions(job_id)
WHERE status IN ('DISPATCHING', 'RUNNING');
```

We can keep `UPDATE_EXECUTION_SQL` and `INSERT_OUTBOX_SQL` in separate SQL statements, but apart of the same transaction, which will fail as a whole if any of these parts fail
```sql
-- UPDATE_EXECUTION_SQL
UPDATE job_executions
SET status = 'DISPATCHING'
WHERE run_id = :run_id
  AND status = 'QUEUED'
RETURNING run_id;

-- INSERT_OUTBOX_SQL
INSERT INTO outbox (
    execution_id,
    event_type
)
VALUES (
    :run_id,
    'DISPATCH_JOB'
);
```

### Job Completion
When a job completes, a `POST` is made to `/executions/{id}/complete`. When that arrives, we will need to check if there were any upstream or downstream jobs that got queue'd

In the DAG:
```
A --
    --G
B --

### Handler Failures
There are a few failure modes in the handler to cover

#### Failed Event Before Outbox
In the general flow below, this would be if 1 happens, but something fails in 2 / 3 before 4 can be acked. In this scenario SQS will continuously send the message (at least once semantics), and the handler needs to ensure idempotent processing

![Workflow Scheduler Excalidraw](/img/workflow_scheduler_excalidraw.png)

To do this we need to use an idempotent key from SQS such as `hash(s3_bucket, object_key, version_id)` for the S3 file creation event. During event handling, we would insert this key into the `job_executions` table, and use `event_id` as the specific check. To do this we use the Postgres command `INSERT ... ON CONFLICT DO NOTHING RETURNING run_id`, which essentially says insert this row only if it doesn't exist. If this row doesn't exist, return the new `run_id`, and if it does exist the `RETURNING` syntax produces no rows. Even if groups overwrite the file, the `version_id` will change, so this will re-fire

Based on whatever we get from the insert, we then need to create an outbox event - if the insert produces something, we create an outbox event. If it returns nothing we know we don't have to create the outbox event. In both scenario's we ack SQS

SQL for what needs to happen on Postgres:
```SQL
INSERT INTO job_executions (
  run_id, job_id, event_id, status, requested_at
)
VALUES (
  gen_random_uuid(), :job_id:, :event_id:, 'QUEUED'. NOW()
)
ON CONFLICT (event_id) DO NOTHING
RETURNING run_id
```

Python pseudocode
```python
def handle_sqs_event(event):
  event_id = event["event_id"]
  job_id = event["job_id"]
  with postgres_transaction() as tx:
    run_id = tx.fetch_one(SQL_FROM_ABOVE)
    if run_id is not None:
      tx.execute(
        """
          INSERT INTO outbox (
            execution_id, event_type
          )
          VALUES (%s, 'DISPATCH_REQUESTED')
        )
        """, (run_id,)
      )
  
  # not reaching this line is the whole point of above
  sqs.delete_message(event["receipt_handler"])
```

***This is not completely sufficient for what needs to happen for outbox semantics, this just describes how we can handle event idempotency***

## Dispatcher
The dispatcher should simply poll the outbox and check whether queue'd jobs are eligible for execution. Once the dispatcher believes a queue'd job is ready for execution, it will send it off to the compute plane to run, and afterwards will loop over dependencies and request their execution. The dispatcher can also run background jobs to check for stale executions that have ran over their lease execution time

A job can run as long as none of its upstream or downstream jobs are running. A job can be queue'd in either scenario as long as an existing instance of itself isn't already queued



## Questions
- What handles a finish job request? Handler? It needs to update downstream jobs want to execute

```python
def complete(execution_id):
    with postgres_transaction():
        execution = mark_completed_once(execution_id)

        if execution.was_already_completed:
            return

        for downstream in get_downstream_jobs(execution.job_id):
            enqueue_or_coalesce(downstream)
```

- "The worker renews its execution lease while running." A spark job can't and shouldn't do this. I guess we should just use Databricks somehow to tell the current status of a job. How would we do this with native spark cluster?

- What are the indexes on the table so each of these decisions happens efficiently?

#### Tradeoffs

Execution decisions (when to run job A, what defines a job as already queue'd). i.e. in [handler](#handler) during the run event we talk about how multiple events can all request job A to run, and those events should all be treated differently. They may relate to different incoming files, different tables, etc that all need the same A, B, or G logic to run on them. This decision can be defined as our ETL logic in A, B, and G is re-usable, and so our handlers can create different DAG runs based on those. A job G handling event 1 can run in parallel to a job A handling event 2. This directly enforced `workflow_run_id` which defines the specific event + job that runs over a delta table. If jobs run over different delta tables this is completely fine, if multiple jobs end up writing to the same delta table then we reintroduce our original problem

Initially had a dispatcher to poll the outbox, but realized it would be locking upstream / downstream rows too often. We re-did the dispatcher to instead be a state handler, and the outbox is more a queue of events that have happened that the state handler needs to inspect. If a job A comes in from a file drop, it's sent to the outbox, and the state handler recognizes it can run. It then sends that job to the compute plans to run, and afterwards sends a full list of requests to the handler for all downstream jobs. Those all create outbox events for the state handler to check, and it would recognize that G is unable to run since A is currently being processed

We chose to use a recursive CTE in postgres given our constraints on number of total jobs is small. However, this meant that on every job completion we had Postgres traverse every dependency graph that any specific job was apart of to lock those job ID's and check. The new requirement was essentially that no upstream nor downstream jobs could be running at the same time as this one, but parallel (same level) jobs could run

***Forcing the usage of read committed as isolation level*** that our application protocol depends on. It is strictly needed to ensure our dispatch update logic is true, where repeatable read is a lot more 

### To Test
1. In `A -> B -> G`
- `t=0` B starts
- `t=1` B finishes
- `t=2` G starts
- `t=3` A requested execution
- `t=4` A starts
- `t=5` G finishes
- In the above scenario, given the `job_id` locks in [outbox concurrency](#outbox-concurrency), G would have started even though an upstream job is running
2. 