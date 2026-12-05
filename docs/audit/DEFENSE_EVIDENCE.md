# Тарихи нұсқа · Қорғауда ашатын дәлелдер

Бұл материал бұрынғы тексерістің snapshot-ы. Ағымдағы нәтижелер [портфолио индексінде](../portfolio/LAB_PORTFOLIO.md) көрсетілген.

| Талап | WBS коды | Код файлы | Тест | Нәтиже | GitHub дәлелі |
|---|---|---|---|---|---|
| Студент тіркеліп, каталогтан өтініш береді | 1.3.1–1.3.3 | [FastAPI](../../backend/app/main.py) | [Enrollment E2E](../../frontend/e2e/enrollment.spec.js) | Браузер тіркеу, өтініш, күйді қамтиды; API қайталау мен жеке кестені қамтиды | [CI](https://github.com/SerikFV/sport-enrollment/actions/workflows/ci.yml) |
| Әкімші топ пен шешімді басқарады | 1.4.1–1.4.2 | [React](../../frontend/src/main.jsx) | [Enrollment API](../../backend/tests/test_enrollment.py) және E2E | Құру, өзгерту, лимит, қабылдау/бас тарту тексерістері | [CI](https://github.com/SerikFV/sport-enrollment/actions/workflows/ci.yml) |
| Жаттықтырушы қатысуды тіркейді | 1.4.3, 1.5.1 | [API](../../backend/app/main.py) | [Operations API](../../backend/tests/test_operations.py) және E2E | Өз тобы, бөтен топ 403, тарих және студент статистикасы | [CI](https://github.com/SerikFV/sport-enrollment/actions/workflows/ci.yml) |
| Есеп пен PDF/Excel/JSON | 1.5.2–1.5.3 | [Backend reporting](../../backend/reporting) | [Report tests](../../backend/tests/test_project_reports.py) | Fixture және нақты GitHub REST тексерілді; Ollama бөлек | [Report workflow](../../.github/workflows/status.yml) |
| Схема және оқшауланған демо | 1.2.3, 1.6.1–1.6.2 | [Alembic](../../backend/alembic), [Compose](../../docker-compose.yml) | [TEST_RESULTS](../testing/TEST_RESULTS.md) | CI, health және browser smoke | [Project checks](../../.github/workflows/ci.yml) |
| Көшіру, оқыту, қабылдау | 1.7–1.8 | [Көшіру рәсімі](../planning/DATA_MIGRATION.md) | [UAT](../testing/UAT_PROTOCOL.md) | Сыртқы дәлел күтілуде | [Толық 5-ЗЖ](../labs/lab-05/FULL_REPORT.md) |

Алдымен [WBS](../planning/WBS.md), [үш релиз](../planning/RELEASE_PLAN.md) және [Capacity](../planning/CAPACITY.md) кестелерін ашамын. Сосын өнімде бір өтінішті және браузер тестін көрсетемін.
