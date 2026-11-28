# Архитектура

React бір origin арқылы FastAPI REST API-іне жүгінеді. FastAPI транзакцияларын SQLAlchemy арқылы PostgreSQL орындайды. Alembic схеманы нұсқалайды. Сессия токенінің SHA-256 дайджесті ғана сақталады. API рөл мен ресурстың иесін тексереді.

```mermaid
erDiagram
    ROLES ||--o{ USERS : grants
    USERS ||--o{ SESSIONS : authenticates
    USERS ||--o{ GROUPS : coaches
    SPORTS ||--o{ GROUPS : contains
    GROUPS ||--o{ ENROLLMENTS : receives
    USERS ||--o{ ENROLLMENTS : applies
    GROUPS ||--o{ SCHEDULES : schedules
    ENROLLMENTS ||--o{ ATTENDANCE : records
    USERS ||--o{ NOTIFICATIONS : receives
```

Өтініш орынға кепілдік бермейді. Әкімші бекіткен кезде топ жолы құлыпталып, тіркелгендер саны атомарлы жаңартылады. Бір студент пен секцияға бір өтініш рұқсат етіледі.
