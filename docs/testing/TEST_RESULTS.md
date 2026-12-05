# «Спорт» тексеру қорытындысы

Тексеру синтетикалық дерек пен оқшауланған Compose/PostgreSQL және SQLite базаларында жасалады. Өндірістік деректерге өзгеріс жасалмады.

| Тексеру | Дәлел |
|---|---|
| Backend, PostgreSQL және SQLite | [API suite](../../backend/tests) · [Junit артефакттары](https://github.com/SerikFV/sport-enrollment/actions/workflows/ci.yml) |
| Frontend, React build, Playwright | [Рөлдік сценарийлер](../../frontend/e2e/enrollment.spec.js) · [Жобалық есептер](../../frontend/e2e/project-reports.spec.js) |
| Workflow және Windows smoke | [Project checks workflow](https://github.com/SerikFV/sport-enrollment/actions/workflows/ci.yml) |

GitHub API мен Ollama үшін тесттік жауаптар пайдаланылды. Бұл нақты сыртқы сервис қолжетімділігі туралы дәлел емес. Сыртқы кафедра UAT, деректер импорты, оқыту және тапсыру туралы хаттамалар күтілуде.

## Жергілікті нәтиже · 2026-12-05

- PostgreSQL 16: **13 өтті, 0 құлады**. `alembic upgrade head` және `alembic check` өтті.
- SQLite: **13 өтті, 0 құлады**. Бөлек `sport_test.db` қолданылды.
- React/Vitest: **2 өтті, 0 құлады**. ESLint және build сәтті аяқталды.
- Chromium/Playwright: **6 өтті, 0 құлады**. Қосылған әкімші сценарийі секция ашуды, топ ашуды, 0 мәніне шектеуді және 12→18 орынның сақталуын тексереді. Алғашқы тексерісте алдыңғы Compose образында 0-ге арналған браузер атрибуты болмады (5 өтті, 1 құлады); образ жаңа өзгеріспен қайта жиналып, толық suite өтті.
- Portfolio есептеулері: **4 өтті, 0 құлады**; Ruff және жергілікті Compose `/api/health` сәтті.
