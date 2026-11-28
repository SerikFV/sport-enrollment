# 10-ЗЖ · CI және DORA

## Мақсат

Қайталанатын CI мен өндірістік жеткізу өлшемін дайындау.

## Құрал және орындалуы

Ruff, PostgreSQL/SQLite, frontend lint/build/test, Playwright, Compose, audit және Windows smoke workflow-ға біріктірілді. Backup пен rollback қадамдары бекітуге дайын.

## Нәтиже және ашық шарт

CI іске қосылды. Өндірістік журнал жоқ, DORA бос. Deployment фактілері CSV арқылы ғана есептеледі.

## Дәлелдер

[Релиз нұсқаулығы](../../portfolio/OPERATIONS.md) · [DORA скрипті](../../../scripts/dora_metrics.py) · [Workflow](https://github.com/SerikFV/sport-enrollment/actions/workflows/ci.yml)
