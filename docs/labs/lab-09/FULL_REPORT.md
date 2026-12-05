# 9-ЗЖ · Scrum және Kanban

**«Спорт» · Файзуллаев Серик**

Репозиторийдегі эталон аудиті пайдаланылды. Осы сессияда Word түпнұсқасын қайта ашуға Drive рұқсат бермеді. [Талаптар картасы](../../audit/ETALON_1_15_ALIGNMENT.md) · [Бірыңғай дерек](../../../project-data/portfolio.json).

## Workflow

Backlog → Ready → In Progress → Review → Done. DoR: иесі, GWT және анық тәуелділік. DoD: тест дәлелі, шолу, сыртқы қабылдау керек болса хаттама. WIP: In Progress ≤1, Review ≤1. [Процесс](../../process/WORKFLOW.md).

## Екі оқу спринті

| Спринт | Мақсат/Backlog | Throughput | WIP | Cycle time сағ |
| --- | --- | --- | --- | --- |
| S1 | Студент тіркеліп, секцияға өтініш қалдырады / US-01, US-02, US-03, US-04, US-05, US-06, US-07 | 2 | 1 | 48.0 |
| S2 | Әкімші шешімі мен жаттықтырушы қатысуын тексереді / US-08, US-09, US-10, US-11, US-12, US-13, US-14, US-15 | 2 | 1 | 36.0 |

![CFD](../../../reports/labs/figures/sprint-cfd.png)

Throughput — аяқталған issue, WIP — кезең соңы In Progress + Review, cycle time — In Progress→Done медиана. [Оқу CSV](../../../project-data/sprint-learning.csv).

## Review, retrospective және нақты GitHub

Review жоспары: S1 студенттік жол, S2 шешім мен қатысу. Жақсарту: Review-де 24 сағаттан асқан элемент үлесін кейінгі екі аптада өлшеу, иесі — орындаушы. Нақты Projects оқиғасы берілмеді. [1-терезе](../../../reports/labs/evidence/window-1.md) 17 commit және [2-терезе](../../../reports/labs/evidence/window-2.md) 6 commit — REST дерегі, sprint throughput емес.

## Қабылдау кестесі

| Критерий | Дәлел | Мәртебе |
| --- | --- | --- |
| Мақсат, backlog, CFD | Оқу модель | Дайын |
| Нақты екі спринт | Projects | Рұқсат жоқ |

## Қорытынды

Спринт симуляциясын GitHub фактілерінен ажыраттым.
