# 10-ЗЖ · CI/CD және DORA

**«Спорт» · Файзуллаев Серик**

Репозиторийдегі эталон аудиті пайдаланылды. Осы сессияда Word түпнұсқасын қайта ашуға Drive рұқсат бермеді. [Талаптар картасы](../../audit/ETALON_1_15_ALIGNMENT.md) · [Бірыңғай дерек](../../../project-data/portfolio.json).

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

## Қабылдау кестесі

| Критерий | Дәлел | Мәртебе |
| --- | --- | --- |
| Pipeline | Actions | Орындалды |
| DORA | Production registry | Үш метрикаға дерек жоқ |

## Қорытынды

Deploy оқиғаларын тіркеу басталғанда DORA қайта есептеледі.
