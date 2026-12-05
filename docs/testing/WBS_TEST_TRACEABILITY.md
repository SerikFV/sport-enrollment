# Жұмыс пакеті мен тест дәлелі

API маршруттарының префиксі — `/api`. Модельдер [models.py](../../backend/app/models.py), маршруттар [main.py](../../backend/app/main.py), панельдер [main.jsx](../../frontend/src/main.jsx), жобалық есеп интерфейсі [ProjectReports.jsx](../../frontend/src/ProjectReports.jsx) файлдарында. Автоматты тексеру сыртқы қабылдаудан бөлек тіркеледі.

| WBS коды | Функция | Backend дәлелі | Frontend дәлелі | Тест | Нәтиже |
|---|---|---|---|---|---|
| 1.2.3 | PostgreSQL және рөлдер | Alembic, `User`, `Role`, `Login` | Рөлге қарай мәзір | `alembic check`, [аккаунттар](../../backend/tests/test_accounts.py) | Схема мен негізгі рұқсаттар тексеріледі |
| 1.3.1 | Каталог және бос орын | `GET /sports`, `GET /groups`, `Sport`, `Group` | «Секциялар» карточкалары | [Enrollment E2E](../../frontend/e2e/enrollment.spec.js) | Браузерде тексерілді |
| 1.3.2 | Тіркелу және кіру | `POST /auth/register`, `POST /auth/login` | Login және тіркелу | [аккаунттар](../../backend/tests/test_accounts.py), Enrollment E2E | Тексерілді |
| 1.3.3 | Өтініш, қайталама, мәртебе, өз кестесі | `POST/GET /enrollments`, `Enrollment`; `GET /schedules?mine=true` | «Өтініштерім», «Тек өз топтарым» | [өтініш](../../backend/tests/test_enrollment.py), [операциялар](../../backend/tests/test_operations.py), Enrollment E2E | Қайталама өтініш және жеке кесте API-де; жіберу мен күй браузерде |
| 1.4.1 | Секция және топ құру/өңдеу, орын шегі | `POST/PUT /sports`, `POST/PUT /groups`, `Group.capacity` | Секция және топ редакторы | Enrollment E2E, [өтініш](../../backend/tests/test_enrollment.py), [операциялар](../../backend/tests/test_operations.py) | Құру, шекті өңдеу және бос орын тексеріледі |
| 1.4.2 | Қабылдау/бас тарту, соңғы орын | `PATCH /enrollments/{key}`, PostgreSQL row lock | Өтінішті шешу пішіні | [өтініш](../../backend/tests/test_enrollment.py), Enrollment E2E | Бас тарту, қайталама шешім, қатар қабылдау API-де; қабылдау браузерде |
| 1.4.3 | Өз топтары, кесте, қатысу тарихы және бөтен топ | `GET /groups`, `GET /schedules`, `PUT/GET /attendance`, `Schedule`, `Attendance` | «Топтарым», «Кесте», «Қатысу» | [операциялар](../../backend/tests/test_operations.py), Enrollment E2E | Бөтен топқа 403, тарих және кесте API-де; қатысу браузерде |
| 1.5.1 | Хабарламалар, қатысу статистикасы | `GET /notifications`, `GET /attendance/stats`, `Notification` | «Хабарламалар», «Қатысуым» | [операциялар](../../backend/tests/test_operations.py), Enrollment E2E | Тексерілді |
| 1.5.2 | Dashboard, кезең, KPI, API қатесі, AI fallback | `GET /admin/project-reports`, [reporting/](../../backend/reporting) | «Жобалық есептер» | [API](../../backend/tests/test_project_reports.py), [браузер](../../frontend/e2e/project-reports.spec.js) | Fixture және нақты GitHub REST тексерілді; Ollama мен Projects итерациясы күтілуде |
| 1.5.3 | PDF/Excel/JSON | `GET /admin/project-reports/{id}/{kind}`, [exports.py](../../backend/reporting/exports.py) | Үш жүктеу батырмасы | [API](../../backend/tests/test_project_reports.py), [браузер](../../frontend/e2e/project-reports.spec.js) | Fixture және нақты GitHub есебінен үш экспорт API-де; JSON жүктеу браузерде |
| 1.6.2 | Compose, health, қауіпсіздік | `GET /health`, [Compose](../../docker-compose.yml) | Сайттың іске қосылуы | CI және жергілікті health сұрауы | Жергілікті және CI дәлелі, сыртқы стенд бөлек |
| 1.7–1.8 | Кафедра дерегін импорттау, оқыту, тапсыру | [Миграция рәсімі](../planning/DATA_MIGRATION.md) | [Оқыту жоспары](../planning/TRAINING.md) | [UAT](UAT_PROTOCOL.md) | Дерек жиыны мен сыртқы қабылдау күтілуде |

Нақты орындалған suite және шектеулер [TEST_RESULTS.md](TEST_RESULTS.md) файлында.
