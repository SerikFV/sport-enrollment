# Тарихи өлшемдер және тексеру журналы · «Спорт» тексеру қорытындысы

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

[GitHub Actions run 47538927736](https://github.com/SerikFV/sport-enrollment/actions/runs/47538927736) — WBS пен топ редакторы өзгерген `bece0ed` коммитінің нәтижесі, **Success**. Windows smoke, Compose және Playwright job өтті.

## Нақты GitHub Dashboard · 2026-12-05

Тікелей GitHub REST сұрауы өтті. Контейнердегі TLS сұрауы бастапқыда сенім тізбегінен құлады. Бұлттық Compose-та backend-ке сенімді CA жинағын тек оқылатын режимде тіркеген соң, 29 қараша – 5 желтоқсан аралығында 10 ашық Issue, 0 жабық Issue, 3 commit және 0 ашық Risk/Blocked алынды. Бұл сол сәттегі өлшем. Браузер KPI және графикті көрсетті, API нақты есептен PDF/Excel/JSON берді. Ollama қолжетімсіз кезде Python қорытындысы қолданылды. Нақты Ollama жауабы және Projects итерациясы әлі тексерілмеген.

## Main портфолиосының қайта тексерісі

2026-12-05. SQLite және PostgreSQL әрқайсысы 13/13; React 2/2; есеп құралдары 4/4. Оқшау Compose health және Streamlit бірыңғай дерек моделі тексерілді. Алғашқы браузер қайталауында Tab React өрісі пайда болмай тұрып басылды. Тест көрінуді күтуге өзгертілді. Аралық қайталау бір базада логин rate limit-іне тірелді; соңғы Chromium/Playwright тексерісінде бөлек жаңа тест базасымен 6/6 сценарий өтті. Өндірістік базаға өзгеріс жасалмады.

## 2026-12-05 сәйкестік түзетуінің өлшемі

Backend 14 бірегей тест, PostgreSQL және SQLite екі ортасы. Frontend Vitest 2 бірегей тест, Playwright 6 сценарий, portfolio 4 тест. Жиыны 26 бірегей тексеріс және екі база ескерілгенде 40 іске қосылым. Соңғы passed/failed/skipped мәндерін нақты CI JUnit және Playwright артефакттары береді.

SQLite backend coverage (app + reporting, statement) 86,99%. Vitest frontend statement coverage 21,98%, branch coverage 15,02%. Бұл frontend компоненттік тест coverage-ы, Playwright қамтуы оған қосылмаған. CI XML/JSON/LCOV және JUnit артефакттарын сақтайды.

WBS API арқылы 8 бағыт, 24 пакет, 161 сағат, 119 сағат және 42 сағат тапшылық қайтарылады. React Playwright осы сандарды браузерде тексереді. API risk_count тестінде ашық Risk/Blocked, жабылған Risk және белгісіз Issue бөлек тексерілді.

Сәйкестік түзетуінің жергілікті нәтижесі: PostgreSQL 14/14, SQLite 14/14, Vitest 2/2, Playwright 6/6, portfolio calculation 4/4. Барлығы 40 passed execution, 0 failed, 0 skipped, 26 бірегей тексеріс. Streamlit AppTest өтті. Нақты GitHub API 9 жабық / 4 ашық / 3 Risk / 2 Blocked қайтарды, PDF/Excel/JSON экспорттарының сигнатурасы тексерілді. Алғашқы браузер тексерісіндегі ескі 6 бағыт күтімі түзетілген соң толық қайталау өтті.

[Сәйкестік түзетуінің толық CI-ы](https://github.com/SerikFV/sport-enrollment/actions/runs/47554138624) өтті. [Жаңа апталық есеп](https://github.com/SerikFV/sport-enrollment/actions/runs/47554169950) қолмен main тармағында орындалды. Cron дүйсенбі 04:00 UTC, яғни 09:00 Asia/Qyzylorda. Келесі нақты scheduled run-ды тексеру ашық.
