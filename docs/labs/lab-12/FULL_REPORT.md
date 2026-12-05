# 12-ЗЖ · AI Evaluation

**«Спорт» · Файзуллаев Серик**

Репозиторийдегі эталон аудиті пайдаланылды. Осы сессияда Word түпнұсқасын қайта ашуға Drive рұқсат бермеді. [Талаптар картасы](../../audit/ETALON_1_15_ALIGNMENT.md) · [Бірыңғай дерек](../../../project-data/portfolio.json).

## Feature card және labels

Мәтін санатын ұсыну; қабылдау, лимит немесе рұқсат туралы шешімді AI қабылдамайды. Dataset — алты класс, 30 кандидат, адам бекіткен gold labels жоқ. [Dataset](../../../reports/ai-evals/candidates.tsv). Keyword baseline 27/30 = 90%; macro F1 0.901. Тарихи TF-IDF 80% / 0,790 бөлек.

## Класс нәтижелері

| Класс | Support | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| enrollment | 5 | 1.000 | 0.800 | 0.889 |
| schedule | 5 | 1.000 | 1.000 | 1.000 |
| group | 5 | 1.000 | 0.600 | 0.750 |
| attendance | 5 | 1.000 | 1.000 | 1.000 |
| notification | 5 | 1.000 | 1.000 | 1.000 |
| other | 5 | 0.625 | 1.000 | 0.769 |

| Нақты / болжам | enrollment | schedule | group | attendance | notification | other | invalid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| enrollment | 4 | 0 | 0 | 0 | 0 | 1 | 0 |
| schedule | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| group | 0 | 0 | 3 | 0 | 0 | 2 | 0 |
| attendance | 0 | 0 | 0 | 5 | 0 | 0 | 0 |
| notification | 0 | 0 | 0 | 0 | 5 | 0 | 0 |
| other | 0 | 0 | 0 | 0 | 0 | 5 | 0 |

## Zero/few-shot және құн

Zero-shot бір жарамды классты ғана сұрайды; few-shot тәуелсіз мысалдар қосады. Екеуі бір future gold set пен seed бойынша салыстырылады. Ollama registry 403 және жергілікті сервис жоқ. LLM дәлдігі мен құны өлшенбеді. Қуат құны = ватт/1000 × сағат × тариф. Prompt injection, шағын үлгі және құпия дерек тәуекелі бар. [Eval CLI](../../../scripts/ai_eval.py) · [ADR](../../adr/ADR-002-ai-classification.md).

## Қабылдау кестесі

| Критерий | Дәлел | Мәртебе |
| --- | --- | --- |
| Baseline және confusion matrix | Нақты keyword run | Дайын |
| Gold labels және LLM | Адам / Ollama | Күтілуде |

## Қорытынды

NO-GO сақталды. Адам бекіткен эталонсыз және нақты LLM салыстыруынсыз автоматты іске қосу жоспарланбайды.
