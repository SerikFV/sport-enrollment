# 10-ЗЖ · CI/CD және DORA

**«Спорт» · Файзуллаев Серик**

Негізгі дерек — «Спорт» жобасының бұрынғы 10-ЗЖ есебі және ортақ репозиторий деректері. Құрылымы мен қабылдау критерийлері оқытушының архивтегі 10-ЗЖ Word эталоны бойынша тексерілді. [Жоба деректері](../../../project-data/portfolio.json).

## Pipeline

Ruff, PostgreSQL/SQLite pytest, ESLint, Vitest, React build, аудит, Docker, Playwright және Windows smoke. [Workflow](../../../.github/workflows/ci.yml) · [Бірінші main CI](https://github.com/SerikFV/sport-enrollment/actions/runs/47541668506).

## Төрт метрика

| Метрика | Формула | Факт |
| --- | --- | --- |
| Deployment frequency | Сәтті production deploy / апта | Тіркелген 0; сыртқы deploy дерегі жоқ |
| Lead time | Commit → deploy медиана | Дерек жоқ |
| Change failure rate | Бұзған deploy / deploy | Бөлгіш жоқ |
| Time to restore | Әсер басы → қалпына келу | Дерек жоқ |

[Production REST](https://api.github.com/repos/SerikFV/sport-enrollment/deployments?environment=production). CI сәттілігі деплой ретінде саналмайды.

## Release және rollback

SHA, артефакт, preflight, рұқсатты терезе → backup пен бөлек restore → migration/health → рөлдік smoke. Қате болса жазуды тоқтату және алдыңғы үйлесімді образ не backup қалпына келтіру. [Runbook](../../devops/RELEASE_RUNBOOK.md). Екі әрекет: әр production іске қосылымына 100% SHA және timestamp тіркеу; қалпына келтіру жаттығуы ≤4 сағ ретінде өлшеу.

### Пайплайндағы шешім нүктелері

| Кезең | Қабылдау дәлелі | Қате шықса |
| --- | --- | --- |
| Статикалық | Ruff және ESLint сәтті | Пайплайн қызыл, өзгерісті түзету |
| Тексеру | PostgreSQL/SQLite және React тесттері | Нақты тест артефактын ашу, regression-ді қайта тексеру |
| Қаптау | React build, Compose health және browser E2E | Образды шығаруға дейін health пен рөлдік сценарийді тексеру |
| Windows | Docker-сыз PowerShell smoke | Startup журналын тексеру |

Release checklist. SHA-ны бекіту → health тексеру → бекітілген терезе → сынақ backup/restore → үш рөлдік smoke → өзгеріс журналы. DORA үшін deploy SHA, ортасы, UTC уақыты мен нәтижесі, incident ашылуы және қалпына келу уақыты тіркеледі. Базалық өлшемдер жоқ кезде жақсарту нәтижесі пайызбен бағаланбайды.

| Жақсарту | Нысана | Тексеру әдісі |
| --- | --- | --- |
| Әр орналастыруға міндетті SHA және timestamp | Келесі 4 аптадағы тіркелген орналастырудың 100%-ы | Release тізімін deploy оқиғаларымен салыстыру |
| Қалпына келтіру жаттығуы | Оқшау тексеріс пен өндірістегі ≤4 сағ мақсат | Жаттығу басталуы, рөлдік smoke және аяқталу уақыты |

Оқшау PostgreSQL 16 ортасында schema-only резервтен 11 кестені қалпына келтіріп, бастапқы кесте тізімімен сәйкестігін тексердім. Толық өндірістік restore пен RTO бөлек жаттығуды қажет етеді. [Жаттығу дәлелі](../../../reports/labs/evidence/restore-drill.json) · [CI нәтижесі](https://github.com/SerikFV/sport-enrollment/actions/runs/47543402185).

## Қабылдау кестесі

| Критерий | Дәлел | Мәртебе |
| --- | --- | --- |
| Pipeline | Actions | Орындалды |
| DORA | Production registry | Үш метрикаға дерек жоқ |

## Қорытынды

Deploy оқиғаларын тіркеу басталғанда DORA қайта есептеледі.
