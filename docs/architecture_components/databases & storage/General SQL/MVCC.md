---
layout: technical
title: Multi Version Concurrency Control (MVCC)
category: Architecture Components
difficulty: Advanced
description: Discussion around Relational SQL Databases
---

# Multi Version Concurrency Control (MVCC)
MVCC is a larger concept than just a protocol as it involves almost all aspects of DBMS design and implementations

It's the most widely used schema in DBMS's, and is used in almost all modern day database management systems that need to implement concurrency controls over transacted data. NoSQL systems, RDBMS, and other database management systems all benefit from it, and even systems that don't support multi-statement transactions still benefit from its usage

MVCC has a DBMS maintain multiple physical versions of a single logical object that's in a database. When transcations write / commit a new object, the DBMS writes a new version of that object, and so as new transactions read that object, it reads the newest version that existed when the transaction started. If there's a transaction inbetween that updates the data, the older transaction will still utilize the older version of the data

The largest fundamental concept is ***writers don't block writers and readers don't block readers***. This is done via versioned assets of data that are kept until all transactions utilizing that data are committed and they can be cleared

Read-only transactions can read a consistent [snapshot](/docs/architecture_components/typical_reusable_resources/typical_distributed_kv_store/ISOLATION_LEVELS.md#isolation-levels) of the database without having to use locks of any kind. Alongside that multi-version DBMS's can easily **support time travel** queries which allow reading of data at a certain point in time

## MVCC Database Design
A DBMS with MVCC enabled will have these implementations typically:
- Versioned storage which stores different versions of the same logical object
- When a transaction begins, the DBMS takes a snapshot of the database (copying transaction status table) 
- DBMS uses the snapshot to determine which version of objects are visible to the transaction

After that, 4 crucial MVCC design decisions are to be made by the actual database designer:
- **Concurrency control protocol**: How does the database handle multiple transactions updating data objects?
    - Two phase locking, timestamp ordering, optimistic concurrency control, etc
    - Snapshot isolation allows for copying of a transaction table to support efficient reads of what data a transaction knows about
    - **Write conflicts** can be solved by first writer wins (when multiple try and update same object)
    - **Write skew anomaly** is still non-serializable, meaning if transaction1 tries to update all white marbles to black, and transaction2 tries to update all black marbles to white, there's potentially no linear serializable sequence for those 2 to occur correctly
- **Version storage**: How the DBMS stores different physical versions of a logical object, and how transactions query that data
    - Append only storage with indexes for sorting on timestamps and keys 
        - Each new version involves updating indexes so transcation can find values efficiently
    - Time travel storage is when a DBMS maintains a separate table called time travel, which stores older versions of tuples. On every update the DBMS copies the old version to the time travel table and overwrites the tuple in the main table with new data
        - Pointers in main table point to old versions of data
    - Delta storage, similar to time travel, stores only deltas of tuples. Transactions can recreate older versions by iterating through the dataset deltas
- **Garbage collection**: Reclaiming physical versions from database over time that are no longer useful
    - Reclaimable if no possible active transcation can "see" it
    - This background vacuuming is done by background threads / processes
- **Index management**: All primary key indexes always point to the version chain head, but how often does the DBMS update indexes on new transactions in that chain
    - This one makes less sense, but idk


## MVCC In Postgres
Postgres is most likely one of the most documented implementations of MVCC:
- [DEV TO Postgres Article](https://dev.to/headf1rst/postgresql-mvcc-internals-from-xminxmax-to-isolation-levels-2g6h)
- [Postgres MVCC Documentation Section](https://www.postgresql.org/docs/7.1/mvcc.html)
- [Random Blogs like Bruce Momjian](https://momjian.us/main/presentations/internals.html)

Postgres MVCC was a way to avoid explicit locking of readers / writers over rows. If a reader was using an entire table for something, and needed consistent view of the data, in the past the entire table would have all rows locked and would stop new writes. [MVCC was designed so that while querying a database each transaction sees a snapshot of data (a database version) as it was some time ago, regardless of the current state of the underlying data. This protects the transaction from viewing inconsistent data that could be caused by (other) concurrent transaction updates on the same data rows, providing transaction isolation for each database session.](https://www.postgresql.org/docs/7.1/mvcc.html). ***The locks acquired for reading never block writing, and the blocks acquired for writing never block reading***

For reference, the 3 phenomena that dictate the transaction isolations specific to postgres:
- **Dirty Read**: A transaction reads data written by a concurrent, *uncommitted*, transaction
- **Non-Repeatable Read**: A transaction re-reads data it has previously read, and finds that data has been modified by another transaction
- **Phantom Read**: A transaction re-executes a query that previously returned a set of rows $S$, which now returns a set of rows $\hat{S}$, different from $S$, due to another recently committed transaction

| Isolation Level 	| Dirty Read 	| Non-Repeatable Read 	|Phantom Read   |
|-------------------|-------------------|-------------------|-------------------|
| Read uncommitted 	| Possible 	    | Possible 	            |Possible       |
| Read committed 	| Not possible 	| Possible 	            |Possible       |
| Repeatable read 	| Not possible 	| Not possible 	        |Possible       |
| Serializable 	    | Not possible 	| Not possible 	        |Not possible   |


### Implementation Basics
Most of the implementation of the different isolation levels is done utilizing transactions (IDs), snapshots (IDs), and metadata columns `xmix` and `xmax` - these represent the transaction IDs that committed the row `xmin`, and potentially the transaction that deleted the row `xmax`
- **INSERT**: A new row is created, and the current transaction's ID is recorded to the `xmin` colum
- **DELETE**: Instead of physically deleting, the row's `xmax` column is updated with the current transaction's ID. This row is now considered a dead tuple, and the tombstone is essentially the `xmax` column being present
- **UPDATE**: Is a delete followed by an insert, where the new row has the changed data

Transactions are started by `BEGIN` statements, and typically end with `COMMIT` - they relate to a set of logic to implement, and essentially grant an ID per transaction (in some cases). Snapshots are not actual physical snapshots of data, they are just the different `xmin` and `xmax` rows that a transaction can see

So for any specific transaction that's reading, writing, or doing anything, for a specific row to be visible, the row must have:
- An `xmin` less than the current transaction ID (creation rule)
- An `xmax` greater than (or NULL) than the current transaction ID (deletion rule)


If both of those things are true, then the current transaction is able to see the row. ***The main difference in postgres isolation levels is how the snapshot ID / transaction ID is managed***

### Isolation Level Implementations
Below describes how the different isolation levels are implemented given the above definitions

A large chunk of the differences relate to how transaction IDs are managed / reused, and how those transaction IDs engage with snapshots

### Read Committed
Read committed will allow both non-repeatable reads, and phantom reads. Every single new statement, whether it's `SELECT`, `UPDATE`, or a job re-running the same `SELECT` statement, will get a new snapshot. Each transaction itself keeps the same transaction ID, but the snapshot that defines what each statement can see will change on each subsequent request

Let's say current the `users` table looks like this at snapshot 99

| Physical Location | ID (PK) | Name | xmin | xmax |
| --- | --- | --- | --- | -- |
| 0 | 1 | Alice | 90 (C) | null |
| 1 | 2 | Bob | 91 (C) | null |

And we have 2 transactions, `Tx A` and `Tx B`
`Tx A` starts `TXID = 100`, and executes its first `SELECT`
- This will create a new snapshot
- `Snapshot1 = {'Committed TXs': {90, 91}, 'In-Progress TXs': {100}}`
- The rows visible to this snapshot is 2 records with Alice and Bob

`Tx B` starts `TXID = 101` and updates the Alice row to Alicia
- Postgres global list of committed tranasctions is now updated to `{90, 91, 101}`, but it doesn't see that `100` is committed

| Physical Location | ID (PK) | Name | xmin | xmax |
| --- | --- | --- | --- | -- |
| 0 | 1 | Alice | 90 (C) | 101 (C) |
| 1 | 2 | Bob | 91 (C) | null |
| 2 | 1 | Alicia | 101 (C) | null |

`Tx A` is still going. It can still run `SELECT` statements inside of its transaction, and according to Read Committed, a completely new snapshot will be created for this specific select statement
- `Snapshot2 = {'Committed TXs': {90, 91, 101}, 'In-Progress TXs': {100}}`
- At this time for this new `SELECT`, `Tx A` will see the 2 rows relating to Alicia and Bob!
- Alicia is different from Alice, and Alicia was a row committed by a different transaction. This defines Non Repeatable Reads (also Phantom to some degree)

#### Read Committed Update Semantics
An `UPDATE` under read committed can operate on a row version that wasn't visible in the snapshot taken when that `UPDATE` began. Same initial example above, `Tx A = 100`, `Tx B = 101` and `Tx B` executes:
```sql
BEGIN;
UPDATE users SET name = 'Alicia' WHERE id = 1;
-- No COMMIT yet
```

Postgres, at that exact time after running the update, will have the following physical table:
| Physical Location | ID (PK) | Name | xmin | xmax |
| --- | --- | --- | --- | -- |
| 0 | 1 | Alice | 90 (C) | 101 (IP) |
| 1 | 2 | Bob | 91 (C) | null |
| 2 | 1 | Alicia | 101 (IP) | null |

If `Tx A` executes:
```sql
UPDATE users
SET name = 'Alice Smith'
WHERE name = 'Alice';
```

The Snapshot at the start of that exact `UPDATE` command will have something like `SnapshotA = {"in_progress_other_transactions": {101}, "committed_before_snapshot": {90, 91}}`. This means the `UPDATE` command from `Tx A` will use the initial Alice row at physical location 0, and the Bob row. When `Tx A` attempts to do this, it will see `101 (IP)` existing in that physical location already, so it can't actually update that row. At some point `Tx B` will run `COMMIT`, and then the table will become
| Physical Location | ID (PK) | Name | xmin | xmax |
| --- | --- | --- | --- | -- |
| 0 | 1 | Alice | 90 (C) | 101 (C) |
| 1 | 2 | Bob | 91 (C) | null |
| 2 | 1 | Alicia | 101 (C) | null |

The major caveat is that `Tx A` original snapshot hasn't changed - the `UPDATE` command was still in progress, and so no new snapshot was ever invoked. After `Tx B` commits, the `Tx A` command can no longer update the original Alice tuple because it was successfully superseded (and committed). From here Postgres will essentially follow the rows update chain, and will discover the new Alicia row via a `ctid` pointer. After it does this, the `UPDATE` command for `Tx A` will re-evaluate, and since there's nothing with `WHERE = Alice`, nothing will update

***However***, if the command was `WHERE ID = 1`, there would be a row that is qualified, and that row would be Alicia:
```sql
UPDATE users
SET name = 'Alice Smith'
WHERE id = 1;
```

| Physical Location | ID (PK) | Name | xmin | xmax |
| --- | --- | --- | --- | -- |
| 0 | 1 | Alice | 90 (C) | 101 (C) |
| 1 | 2 | Bob | 91 (C) | null |
| 2 | 1 | Alicia | 101 (C) | 100 (IP) |
| 2 | 1 | Alice Smith | 100 (IP) | null |

At the end, even though `Tx B` ran "in the middle", the `Tx A` result will be available at the end. A normal `SELECT` will retain its statement level view, even if another transaction commits in the middle, however an `UPDATE` has an additional concurrency requirement. This is known as **EvalPlanQual (EPQ)**, and is even mentioned in the [postgres source code README](https://github.com/postgres/postgres/blob/master/src/backend/executor/README?utm_source=chatgpt.com#L367-L374)

Postgres directly calls this out in their [Read Committed documentation](https://www.postgresql.org/docs/7.1/xact-read-committed.html) - "If a target row found by a query while executing an UPDATE statement (or DELETE or SELECT FOR UPDATE) has already been updated by a concurrent uncommitted transaction then the second transaction that tries to update this row will wait for the other transaction to commit or rollback. In the case of rollback, the waiting transaction can proceed to change the row. In the case of commit (and if the row still exists; i.e. was not deleted by the other transaction), the query will be re-executed for this row to check that the new row version still satisfies the query search condition. If the new row version satisfies the query search condition then the row will be updated (or deleted or marked for update). Note that the starting point for the update will be the new row version; moreover, after the update the doubly-updated row is visible to subsequent SELECTs in the current transaction. Thus, the current transaction is able to see the effects of the other transaction for this specific row."

### Repeatable Read
In the Repeatable Read isolation level, a snapshot is created only once when the first SQL statement in the transaction is executed. In this scenario, the same snapshot is then reused until the transaction ends. In this scenario even if `Tx B` changes data and commits it, `Tx A` continues to judge visibility based on its older, fixed snapshot. This provides a consistent view of data throughout the transaction, and prevents Non-Repeatable Reads and Phantom Reads

In Repeatable Read mode, the `UPDATE` semantics above wouldn't be allowed. On the `Tx A` update, if `Tx A` sees the in progress update it will wait; If `Tx B` rolls back, `Tx A` can continue, if `Tx B` commits then `Tx A` receives `ERROR: could not serialize access due to concurrent update`. Therefore, **applications using this isolation level must be prepared for retries**. The only major caveat to this is that a *transaction can see it's own updates*, so if `Tx A` was doing a bunch of `UPDATE` statements, it would see those tuples inside of it's later statements. This is all known as **snapshot isolation**

"Serializable transaction level provides a rigorous guarantee that each transaction sees a wholly consistent view of the database. However, the application has to be prepared to retry transactions when concurrent updates make it impossible to sustain the illusion of serial execution, and the cost of redoing complex transactions may be significant."

Read only transactions shouldn't have serialization conflicts! They should just be able to use snapshot isolation to ensure non-repeatable and phantom reads are avoided
```sql
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;

SELECT * FROM users WHERE id = 1;
-- Returns Alice; Snapshot1 established

-- Another transaction updates Alice to Alicia and commits

SELECT * FROM users WHERE id = 1;
-- Still returns Alice because Snapshot1 is reused

COMMIT;
```