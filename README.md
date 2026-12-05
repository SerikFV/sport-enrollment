# «Спорт» — спорт секциясына жазылу жүйесі

Студенттер секция таңдап, өтініш пен жаттығу кестесін қарайды. Әкімші секцияларды, топтарды, кестені және шешімдерді басқарады. Жаттықтырушы өз тобының тізімін көріп, қатысуды белгілейді. Қабылдау мен кесте өзгерісі қолданба ішіндегі хабарлама арқылы көрінеді.

Жобаның жоспарлы мақсаттары — өтініш өңдеуді аптасына 6 сағаттан 1 сағатқа қысқарту, толықтықты 100% бақылау, қайталануды болдырмау және қатысуды есепке алу. Кафедрадағы нақты нәтижелер өлшенген жоқ.

Кіру үшін логин немесе email қолданылады. Ашық тіркелу студент аккаунтын ашады. Әкімші «Жаттықтырушылар» бөлімінде аты-жөнін, email, логин және бастапқы құпиясөзді енгізіп, жаттықтырушы аккаунтын аша алады. Әр рөл «Профиль» бөлімінде аты-жөнін, email, логин немесе құпиясөзін қазіргі құпиясөзді енгізіп өзгерте алады. Жаңа құпиясөз кемінде 12 таңбадан тұрады. Бұрын ашылған аккаунттар email арқылы кіріп, профильде логин қоя алады.

## Іске қосу

Docker және Compose v2 керек. Репозиторий түбірінде:

```bash
cp -n .env.example .env
# .env ішіне POSTGRES_PASSWORD мәнін жазыңыз. Hex мәнін openssl rand -hex 24 командасы береді.
docker compose up --build --wait
curl -fsS http://127.0.0.1:8080/api/health
```

Веб қолданба порт 8080, Swagger — `/docs`, OpenAPI JSON — `/openapi.json`. Backend старт кезінде Alembic миграциясын жүргізеді. Жергілікті сенімді CA қолданатын осы бұлтта `docker compose -f docker-compose.yml -f docker-compose.cloud.yml up --build --wait` пайдаланыңыз. CA жинағы build кезінде BuildKit secret арқылы, backend іске қосылғанда тек оқылатын mount арқылы беріледі.

Демо тек оқшауланған сынақ ортасына:

```bash
export DEMO_PASSWORD="$(openssl rand -hex 24)"
docker compose exec -T -e ENABLE_DEMO_SEED=1 -e DEMO_PASSWORD backend python -m app.seed
```

Демо аккаунттар — `admin@example.test`, `coach@example.test`, `student1@example.test`, `student2@example.test`, `student3@example.test`. Енгізілетін құпиясөз — осы терминалдағы `DEMO_PASSWORD`. Қайта seed бұрынғы демо парольді өзгертпейді. Жаңа студент ретінде тіркеліп, үстел теннисіне өтініш жіберіңіз. Әкімші себеп жазып қабылдағаннан кейін студент хабарламаны және «Тек өз топтарым» кестесін тексере алады.

### Windows PowerShell · Docker-сыз

[Python 3.11 немесе жаңарақ нұсқасын](https://www.python.org/downloads/) және [Node.js 24 LTS](https://nodejs.org/) орнатыңыз. Python орнатқышында **Add Python to PATH** жалаушасын белгілеңіз. PowerShell-ді қайта ашып, репозиторий бумасында орындаңыз:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Start-Sport.ps1
```

Алғашқы іске қосу тәуелділіктерді интернеттен жүктейді. Терминалда Vite дайын екенін көрсеткенде [http://127.0.0.1:5173](http://127.0.0.1:5173) мекенжайын ашыңыз. Демо логиндер: `student1@example.test`, `admin@example.test`, `coach@example.test`. Демо құпиясөзін жоба бумасындағы екінші PowerShell терезесінде `Get-Content .\backend\.sport-local\demo-password.txt` командасымен оқыңыз. Тоқтату үшін **Ctrl+C** басыңыз.

SQLite жергілікті демо базасы мен құпиясөзі `backend/.sport-local/` бумасында сақталады. Келесі іске қосуда демо деректері сақталады. Қолданба тек өз компьютеріңізден ашылады. Порт бос болмаса, мысалы `-WebPort 5174 -ApiPort 8001` қосып іске қосыңыз.

Docker-сыз PostgreSQL қолдану үшін PostgreSQL 16-да база ашып, `DATABASE_URL` мәнін SQLAlchemy форматына қойыңыз (`postgresql+psycopg://...`). `backend` ішінде Python 3.11 виртуалды ортасына `pip install -r requirements.txt`, кейін `alembic upgrade head` және `uvicorn app.main:app`. `frontend` ішінде Node.js 24-пен `npm ci && npm run dev`.

## Тексеру

- Backend — бос, бөлек `sport_test` базасын жасаңыз. `DATABASE_URL` сол базаға бағытталсын. `backend` ішінде `pip install -r requirements-dev.txt`, `alembic upgrade head`, `alembic check`, `ruff check .`, `SPORT_TEST_DB=1 pytest`. Тестілеу деректерді тазалайды.
- Frontend — `frontend` ішінде `npm ci`, `npm run lint`, `npm run test`, `npm run build`. Compose пен демо деректері дайын болғанда `npx playwright install chromium`, кейін `npm run e2e`. Дайын Chromium үшін `PLAYWRIGHT_CHROMIUM_PATH` беруге болады.
- Оқу жүктемесі — студенттің демо токенін `SPORT_TOKEN` арқылы беріп, `python3 tests/load/catalog.py` орындаңыз.
- Басқару дашборды — `pip install -r dashboard/requirements.txt`, кейін `streamlit run dashboard/app.py`.
- [GitHub Actions](https://github.com/SerikFV/sport-enrollment/actions) · [Жоба тақтасы](https://github.com/users/SerikFV/projects/2).

## Технология және құжаттама

FastAPI + SQLAlchemy + Alembic, PostgreSQL 16, React + Tailwind CSS, Nginx, Docker Compose және GitHub Actions.
[Архитектура және ER](docs/architecture/README.md) · [Қауіпсіздік](docs/security/THREATS.md) · [Тестілеу және UAT](docs/testing/ACCEPTANCE.md) · [15 ЗЖ портфолиосы](docs/portfolio/README.md) · [Қорғау сценарийі](docs/portfolio/DEFENSE.md).
DORA, бюджет факт, кафедра UAT және бекітілген AI бағалауы үшін бастапқы деректер керек. Тіркелудегі email растау мен парольді қалпына келтіру пилотқа кірмейді. Қолданбаны сыртқы желіге шығарғанда HTTPS және login rate limiting қажет.

## Орындаушылар

Файзуллаев Серик — негізгі орындаушы. Туленов Мухаммедали — талаптар бойынша кеңесші, Мақсат Мирас — әзірлеу және тестілеу бойынша кеңесші, Тойлыбай Амина — коммуникация және қолдау.
