<div align="center">

# SQLabot

**A mini relational database engine written from scratch in pure Python.**

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)
![Status: educational](https://img.shields.io/badge/status-educational-orange)

[Quick start](#quick-start) •
[Supported SQL](#supported-sql) •
[Architecture](#architecture) •
[Testing](#testing) •
[Limitations](#known-limitations)

</div>

---

SQLabot takes a SQL string, validates and parses it, rewrites the query plan, and runs that plan against its own block-based storage. It has a TCP server and an interactive client, and uses only the Python standard library.

It was built as a team project to learn how a DBMS works on the inside. It is not meant for production use.

```text
SQLAbot=# SELECT fullname, gpa FROM student WHERE gpa >= 3.8 ORDER BY gpa DESC LIMIT 5;
fullname      | gpa
--------------+----
Isaac Lewis   | 3.9
Zachary Bell  | 3.9
Zoe Hughes    | 3.9
Alice Johnson | 3.8
Mia Rogers    | 3.8
```

## Features

- **Query optimizer:** a hand-written tokenizer, validator and parser, with rule-based plan rewriting and cost-based join ordering.
- **Query processor:** walks the plan tree to run selections, projections, joins, sorting and limits.
- **Storage manager:** 4 KB blocks in a single file, with a FAT-style allocation table and a hash index structure.
- **Concurrency control:** row-level locking with wound-wait deadlock prevention, plus experimental timestamp and multiversion protocols.
- **Failure recovery:** update logging, periodic checkpoints, an LRU buffer, and undo/redo recovery routines.

Some of these parts are not fully connected to each other yet. See [Known limitations](#known-limitations).

## Quick start

You need **Python 3.10 or newer**. There is nothing to install.

```bash
git clone https://github.com/FedrianzD/SQLabot.git
cd SQLabot
```

Start the server from the repository root:

```bash
python server.py
```

Then open the client in a second terminal:

```bash
python client.py
```

The server listens on `127.0.0.1:8001`. Type `exit` to close the client.

To run a single query without the server, use `python main.py`.

### Sample data

The repository includes a ready-to-use `data.dat` with 50 rows in each table:

| Table     | Columns                                                               |
| --------- | --------------------------------------------------------------------- |
| `student` | `student_id` (PK), `fullname`, `gpa`                                  |
| `course`  | `course_id` (PK), `year`, `coursename`, `coursedescription`           |
| `attends` | `student_id` (PK), `course_id` (PK)                                   |

To restore the original data, stop the server and run this from the repository root:

```bash
python StorageManager/seed.py
```

## Supported SQL

Every statement must end with a semicolon.

| Feature                 | Example                                                                                     |
| ----------------------- | ------------------------------------------------------------------------------------------- |
| Select and limit        | `SELECT * FROM student LIMIT 3;`                                                            |
| Numeric filters         | `SELECT fullname FROM student WHERE gpa > 3.5 AND student_id < 10;`                         |
| Either/or filters       | `SELECT fullname, gpa FROM student WHERE gpa > 3.8 OR gpa < 2.5;`                           |
| Sorting                 | `SELECT fullname, gpa FROM student ORDER BY gpa DESC;`                                      |
| Join                    | `SELECT * FROM student JOIN attends ON student.student_id = attends.student_id LIMIT 3;`    |
| Join using `WHERE`      | `SELECT fullname, course_id FROM student, attends WHERE student.student_id = attends.student_id;` |

Filters accept `=`, `<>`, `<`, `<=`, `>` and `>=`. Joins must compare columns with `=`.

You can also join more than two tables:

```sql
SELECT student.fullname, course.coursename
FROM student
JOIN attends ON student.student_id = attends.student_id
JOIN course ON attends.course_id = course.course_id
LIMIT 3;
```

The client reads one line at a time, so enter this query on a single line.

Transactions are the exception. Type each statement on its own line, and the client sends them together after `commit;`:

```text
begin transaction;
SELECT * FROM student WHERE student_id = 2;
SELECT * FROM attends WHERE student_id = 2;
commit;
```

## Architecture

```mermaid
flowchart TD
    C[client.py] <-->|TCP, JSON replies| S[server.py]
    S --> QP[Query Processor]
    QP -->|SQL text| QO[Query Optimizer]
    QO -->|plan tree| QP
    QP -->|lock requests| CC[Concurrency Control Manager]
    QP -->|read and write rows| SM[Storage Manager]
    CC -->|update log, rollback| FR[Failure Recovery]
    FR -->|restore old values| SM
    SM <--> D[(data.dat)]
    FR <--> L[(log.dat)]
```

The server prints the plan for each query. This is the plan for the three-table join above:

```text
LIMIT: 3
  PROJECT: student.fullname, course.coursename
    JOIN: student.student_id = attends.student_id
      JOIN: attends.course_id = course.course_id
        TABLE: course
        TABLE: attends
      TABLE: student
```

### Project structure

```text
SQLabot/
├── server.py                    # TCP server
├── client.py                    # Interactive client
├── main.py                      # Runs one query without the server
├── data.dat                     # Database file with sample data
├── QueryOptimizer/              # Validator, parser, rewrite rules, cost model
├── QueryProcessor/              # Plan execution
├── StorageManager/              # Block storage, hash index, seed script
├── ConcurrencyControlManager/   # Locking and timestamp protocols
└── FailureRecovery/             # Logging, checkpoints, recovery, LRU buffer
```

Each component's main code is in its `classes.py`, except the optimizer, where the server uses `ParseEngine.py`.

## Testing

Run these from the repository root:

```bash
python -m unittest QueryProcessor.UnitTest
python -m unittest QueryOptimizer.tests.CostEngineTest
python -X utf8 QueryOptimizer/tests/ValidatorTest.py
python FailureRecovery/UnitTest.py
```

The concurrency scenarios run from their own folder. Choose a scenario from 1 to 4 with `-tc`:

```bash
cd ConcurrencyControlManager
python UnitTest.py -p LB -tc 1
```

The `-p` flag is required, but it does not switch protocols yet: every run uses locking.

Two suites currently fail:

- `QueryOptimizer/tests/FullTest.py` fails because `Optimizer` and `RuleEngine` disagree on constructor arguments.
- `StorageManager/UnitTest.py` has one failing test out of six, `test_2_write_block`. It also overwrites `StorageManager/data.dat`.

## Known limitations

**`UPDATE` is not safe to use yet.** It saves the new value as text, then fails with an error, and later queries can hang. If you try it, restart the server and [restore the sample data](#sample-data).

**SQL that does not work yet**

- `INSERT`, `DELETE` and `CREATE TABLE`
- `NATURAL JOIN` and outer joins
- `JOIN ... ON` combined with `WHERE`
- Text values in `WHERE`, such as `fullname = 'Bob Smith'`
- Three or more conditions joined with `AND`
- An `OR` group inside an `AND`, such as `(gpa > 3.8 OR gpa < 2.5) AND student_id < 20`
- Table aliases in the column list, such as `s.fullname`
- `ORDER BY` without `ASC` or `DESC`
- `BEGIN TRANSACTION` in uppercase (use lowercase)

**Engine**

- The client reads up to 4 KB per reply, so large results such as `SELECT * FROM course;` fail. Add a `LIMIT`.
- Reads always scan the whole table, because index lookups are turned off.
- Joins always use a nested loop. A hash join is implemented, but the optimizer never selects it.
- The LRU buffer and full system recovery are only used in tests. Transaction starts and commits are not logged, so the engine cannot recover from a crash.
- Locks from a query outside a transaction are not released until the server restarts.

**Security:** there is no authentication, and the client runs `eval` on server replies. Use it only on your own machine.

## Contributing

Issues and pull requests are welcome. The limitations above are a good place to start.

1. Fork the repository and create a branch.
2. Make your change, and add or update a test for it.
3. Run the [tests](#testing) and open a pull request.

## Authors

SQLabot was built by a team. See the [full list of contributors](https://github.com/FedrianzD/SQLabot/graphs/contributors).

## License

This project does not have a license yet. Please contact the authors before reusing the code.
