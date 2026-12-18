# TaskDis

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-Apache_2.0-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Enabled-2496ED?logo=docker&logoColor=white)
![Status](https://img.shields.io/badge/Status-In_Development-yellow)

# TaskDis

TaskDis is an open-source distributed task scheduling and execution system designed to manage, schedule, and execute tasks across multiple workers.

The project aims to provide a reliable, scalable solution for automating scheduled workloads and managing distributed task execution.

## Development Status

TaskDis is currently under active development and is not yet production-ready.

## Features

- Task configuration and management
- One-time, recurring, and interval-based scheduling models
- Task priority configuration
- Execution status tracking models
- Configurable task timeouts and retry limits
- PostgreSQL persistence
- Database migrations using Alembic
- Automated testing with pytest

## Planned Features

- Distributed task execution
- Go-based workers
- Redis-backed task queues
- Automatic retry handling
- Worker health monitoring
- Execution logging
- REST API endpoints for task management
- CI/CD integration

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Orchestration |
| FastAPI | REST API framework |
| PostgreSQL | Database |
| SQLAlchemy | Object-relational mapping |
| Alembic | Database migrations |
| Pydantic | Data validation |
| Docker | Containerization |
| pytest | Automated testing |

## License

TaskDis is licensed under the Apache License 2.0.

See [LICENSE](LICENSE) for details.

Copyright 2026 Timothy Long.