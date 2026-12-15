# Database Design Specification

## 1. Overview & Architecture
- **Database Engine:** PotsgreSQL17
- **Naming Conventions:** `snake_case` for tables, columns, indexes, and constraints; plural table names.
- **Core Entities:** TaskDis models a distributed task scheduling and execution system consisting of three core entities: tasks, schedules, and executions. Tasks define executable commands and their configuration, schedules determine when tasks should run, and executions track individual execution attempts, statuses, and outcomes.

## 2. Entity Relationship Diagram (ERD)
```mermaid
erDiagram
    TASKS ||--o{ SCHEDULES : has
    TASKS ||--o{ EXECUTIONS : produces

    TASKS {
        uuid id PK
        text name
        text description
        text command
        text_array arguments
        text working_directory
        enum priority
        integer timeout_seconds
        integer max_retries
        boolean enabled
    }

    SCHEDULES {
        uuid schedule_id PK
        uuid task_id FK
        smallint day_of_week
        timestamptz scheduled_at
        enum schedule_type
        time execution_time
        integer interval_seconds
        timestamptz created_at
        text timezone
    }

    EXECUTIONS {
        uuid execution_id PK
        uuid task_id FK
        enum status
        integer attempt_number
        text worker_id
        timestamptz started_at
        timestamptz finished_at
        text error_message
        integer exit_code
    }
```

## 3. Table Definitions

### `tasks`

**Purpose:** Stores task definitions and execution configuration.

| Column | Type | Nullable | Default | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | `UUID` | NO | — | PRIMARY KEY | Unique task identifier |
| `name` | `TEXT` | NO | — | — | Task name |
| `description` | `TEXT` | YES | NULL | — | Optional task description |
| `command` | `TEXT` | NO | — | — | Command to execute |
| `arguments` | `TEXT[]` | NO | Empty array | — | Command-line arguments |
| `working_directory` | `TEXT` | NO | — | — | Execution working directory |
| `priority` | `ENUM` | NO | — | TaskPriority | Task execution priority |
| `timeout_seconds` | `INTEGER` | NO | 60 | CHECK (timeout_seconds > 0) | Maximum execution duration |
| `max_retries` | `INTEGER` | NO | 0 | CHECK (max_retries >= 0) | Maximum retry attempts |
| `enabled` | `BOOLEAN` | NO | TRUE | — | Whether the task is enabled |

---

### `schedules`

**Purpose:** Stores scheduling configurations that determine when tasks execute.

| Column | Type | Nullable | Default | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `day_of_week` | `SMALLINT` | YES | NULL | CHECK (day_of_week BETWEEN 1 AND 7) | Day of recurring execution |
| `scheduled_at` | `TIMESTAMPTZ` | YES | NULL | — | One-time execution timestamp |
| `schedule_type` | `ENUM` | NO | — | TaskScheduleType | Scheduling method |
| `schedule_id` | `UUID` | NO | — | PRIMARY KEY | Unique schedule identifier |
| `task_id` | `UUID` | NO | — | FOREIGN KEY (tasks.id) | Associated task identifier |
| `execution_time` | `TIME` | YES | NULL | — | Local time of recurring execution |
| `interval_seconds` | `INTEGER` | YES | NULL | CHECK (interval_seconds > 0) | Time between executions |
| `created_at` | `TIMESTAMPTZ` | NO | NOW() | — | Schedule creation timestamp |
| `timezone` | `TEXT` | NO | UTC | Validated by application | IANA timezone identifier |

**Schedule Type Constraints:**

| Field | Once | Recurring | Interval |
| :--- | :--- | :--- | :--- |
| `scheduled_at` | REQUIRED | NULL | NULL |
| `day_of_week` | NULL | REQUIRED | NULL |
| `execution_time` | NULL | REQUIRED | NULL |
| `interval_seconds` | NULL | NULL | REQUIRED |

---

### `executions`

**Purpose:** Stores individual task execution attempts, statuses, and outcomes.

| Column | Type | Nullable | Default | Constraints | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `status` | `ENUM` | NO | — | ExecutionStatus | Current execution status |
| `execution_id` | `UUID` | NO | — | PRIMARY KEY | Unique execution identifier |
| `task_id` | `UUID` | NO | — | FOREIGN KEY (tasks.id) | Associated task identifier |
| `attempt_number` | `INTEGER` | NO | 1 | CHECK (attempt_number >= 1) | Current execution attempt |
| `worker_id` | `TEXT` | YES | NULL | — | Assigned worker identifier |
| `started_at` | `TIMESTAMPTZ` | YES | NULL | — | Execution start timestamp |
| `finished_at` | `TIMESTAMPTZ` | YES | NULL | — | Execution completion timestamp |
| `error_message` | `TEXT` | YES | NULL | — | Error details from execution |
| `exit_code` | `INTEGER` | YES | NULL | — | Process exit code |

## 4. Relationships Summary

- **`tasks` → `schedules` (1:N):** A task can have zero or multiple schedules. Each schedule belongs to exactly one task, referenced through `schedules.task_id` → `tasks.id`.
- **`tasks` → `executions` (1:N):** A task can have zero or multiple execution records. Each execution belongs to exactly one task, referenced through `executions.task_id` → `tasks.id`.
- **`schedules` → `executions`:** No direct relationship currently exists. Executions reference their associated task rather than the schedule that initiated them.
- **Referential Integrity:** Foreign key constraints prevent schedules and executions from referencing nonexistent tasks.
- **ORM Relationships:** Bidirectional relationships are implemented using SQLAlchemy's `relationship()` and `back_populates`, allowing navigation between parent and child objects.
- **Deletion Behavior:** Both foreign keys implement `ON DELETE CASCADE`. Deleting a task permanently deletes all associated schedules and execution records.
- **ORM Cascade Behavior:** Parent relationships implement `cascade="all, delete-orphan"` and `passive_deletes=True`. Removing a child from its parent collection marks it for deletion, while PostgreSQL handles cascading deletion of unloaded child records.
- **Task Disabling:** Setting `enabled` to `False` provides a non-destructive alternative to task deletion, preserving associated schedules and execution history.

## 5. Indexing Strategy

PostgreSQL automatically creates indexes for all primary keys.
Additional indexes are explicitly defined based on anticipated
query patterns and foreign key operations.

| Index | Table | Column | Type |
|---|---|---|---|
| ix_schedules_scheduled_at | schedules | scheduled_at | Partial B-tree |
| ix_schedules_task_id | schedules | task_id | B-tree |
| ix_executions_task_id | executions | task_id | B-tree |

### Indexing Rationale

- **scheduled_at:** Supports efficient retrieval of due one-time
  schedules. A partial index excludes NULL values, reducing
  index size and maintenance overhead.

- **schedules.task_id:** Supports task-specific schedule
  retrieval, joins, and cascading deletions.

- **executions.task_id:** Supports execution history retrieval,
  joins, and cascading deletions.

### Future Considerations

Additional indexes may be introduced as query patterns develop.
Index effectiveness will be evaluated using PostgreSQL's
EXPLAIN ANALYZE.

Unnecessary indexing will be avoided to minimize storage
requirements and write overhead.

## 6. Key Design Decisions & Rationale

### UUID Primary Keys
UUIDs are used as primary keys across all three tables to support distributed services generating unique identifiers independently without requiring centralized database sequences.

### Separation of Entities
Tasks, schedules, and executions are stored in separate tables to reduce data duplication and separate task configuration, scheduling logic, and execution history.

### PostgreSQL Native Arrays
Task arguments are stored using PostgreSQL's `TEXT[]` data type to preserve the structure and ordering of command-line arguments without requiring serialization into a single string.

### Enumerated Types
PostgreSQL enums are used to represent task priorities, schedule types, and execution statuses. This restricts stored values to those defined by the corresponding Python enumerations.

### Timezone-Aware Timestamps
Absolute timestamps are stored using `TIMESTAMPTZ` to ensure consistent time handling across distributed services. Recurring execution times use `TIME` alongside a separately stored IANA timezone identifier.

### Database-Level Constraints
Database-level `CHECK` constraints mirror applicable Pydantic validation rules, including positive timeout and interval values, nonnegative retry limits, and valid execution attempt numbers. This protects data integrity independently of application-level validation.

### Conditional Schedule Validation
Schedule-specific constraints enforce the required and prohibited fields associated with one-time, recurring, and interval schedules. These constraints prevent incompatible scheduling configurations from being persisted.

### Nullable Execution Fields
Execution fields such as `worker_id`, `started_at`, `finished_at`, `error_message`, and `exit_code` remain nullable because their values may not be available during every stage of the execution lifecycle.

### Application-Level Timezone Validation
IANA timezone identifiers are validated through Python's `zoneinfo` standard library before persistence, preventing invalid timezone configurations from entering the database through the application.

### Persistent Execution History
Execution records are stored independently of task definitions to support execution tracking, retry management, troubleshooting, and historical analysis.

### PostgreSQL as the Source of Truth
PostgreSQL serves as the authoritative persistent data store for task definitions, scheduling configurations, and execution states. Redis will serve as the task distribution layer rather than the authoritative data store.
