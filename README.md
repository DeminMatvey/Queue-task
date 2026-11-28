# Очередь обращений

Сервис асинхронной обработки обращений: пользователь создаёт обращение, воркер обрабатывает его в фоне (2–5 сек), интерфейс показывает статус в реальном времени через polling.

## Стек и обоснование

| Слой | Выбор | Почему |
|---|---|---|
| Backend | **FastAPI** | Async из коробки, нативная интеграция с `asyncio`-воркером, минимум boilerplate, OpenAPI генерируется автоматически. Для задачи с очередью и async-БД — лучше Django/DRF, где пришлось бы тащить sync-ORM и Celery поверх. |
| Frontend | **Vue 3 + TypeScript + Vite** | Мой основной стек, TS даёт типобезопасность API-контракта, Vite — быстрый dev и HMR. |
| БД | **PostgreSQL 16** | Нужен индекс под `(status, created_at DESC)` и `EXPLAIN ANALYZE` для защиты. PostgreSQL даёт предсказуемый план и `EXPLAIN (ANALYZE, BUFFERS)`. |
| Очередь | **ARQ + Redis** | Async-воркер, нативно сочетается с FastAPI, ретраи с backoff из коробки. Celery — альтернатива, см. «Что улучшить». |
| Контейнеры | **Docker Compose** | `docker compose up` поднимает db, redis, backend, worker и frontend без ручных шагов. |

## Запуск

```bash
cp .env.example .env
docker compose up --build -d
Frontend: http://localhost:5173

API: http://localhost:8000/api/requests

OpenAPI: http://localhost:8000/docs

Health: http://localhost:8000/health

Первая сборка занимает ~1–2 минуты (скачивание образов, pip install, npm install). Повторные — секунды.

## Тесты 
bash
docker compose exec backend pytest


## Seed-записи
При старте backend автоматически создаёт 2–3 демо-обращения, если таблица пуста (см. backend/app/seed.py, вызывается из lifespan). Это позволяет сразу увидеть список в UI без ручного создания.


## Архитектура
requests-queue/
├── backend/
│   ├── app/
│   │   ├── api/          # роуты, зависимости FastAPI
│   │   ├── core/         # логирование, метрики
│   │   ├── db/           # engine, session, Base
│   │   ├── models/       # SQLAlchemy-модель Request
│   │   ├── schemas/      # Pydantic-схемы
│   │   ├── services/     # бизнес-логика: переходы статусов, LLM
│   │   ├── worker/       # ARQ: settings, tasks
│   │   ├── config.py
│   │   ├── main.py
│   │   └── seed.py
│   ├── migrations/       # Alembic
│   ├── tests/            # pytest: 3 обязательных + бонусные
│   ├── Dockerfile
│   └── requirements*.txt
├── frontend/
│   ├── src/
│   │   ├── api/          # клиент, типизированные вызовы
│   │   ├── components/   # Form, List, Card, Badge
│   │   ├── composables/  # useRequests, usePolling
│   │   ├── types/        # TS-типы API
│   │   └── views/
│   ├── Dockerfile        # multi-stage: node build → nginx
│   └── nginx.conf        # статика + proxy /api → backend
├── docker-compose.yml
├── .env.example
└── README.md

Слои backend:

api/routes.py — только HTTP: валидация, вызов сервиса, маппинг исключений в 409/422/404.

services/request_service.py — бизнес-логика: ALLOWED_TRANSITIONS, claim_for_processing (атомарный UPDATE ... WHERE status='queued' RETURNING), finish, fail. Единый источник правды для переходов — используется и API, и воркером, и тестами.

worker/tasks.py — оркестрация: захват → обработка → успех/ретрай/фейл.

models/ — только схема БД, без логики.

## Ключевые решения

- **Статусы:** `queued → processing → done | failed`. `ALLOWED_TRANSITIONS` — декларативный словарь; недопустимый переход → `409`, валидация → `422`.
- **Идемпотентность:** атомарный захват `UPDATE ... WHERE status='queued' RETURNING` — два воркера не возьмут одну задачу; повторная доставка → `None` → выход без побочек.
- **Ретраи:** до 3 попыток, `Retry(defer=2**job_try)`; перед ретраем — сброс в `queued`; на последней — `failed` + `error_reason` + лог.
- **Индекс:** `(status, created_at DESC)` под фильтр + сортировку. На малой таблице возможен `Seq Scan` — нормально.
- **Polling:** каждые 2.5 сек, только пока есть активные; остановка при завершении. Состояния: загрузка / пусто / ошибка.

## Монорепозиторий — компромисс

В тестовом — монорепо (один разработчик, один `compose up`, общие типы). **В проде — два репозитория** (backend/frontend): параллельная разработка без merge-конфликтов, независимые CI/CD и релизы, разные права доступа. Контракт — через OpenAPI + кодогенерацию, не через общую папку типов.

## Docker: только backend

В тестовом frontend в Docker (требование `compose up`). **В разработке — `npm run dev` локально:** Vite HMR мгновенный, не надо пересобирать образ, работают source maps и DevTools. Docker для фронта — только прод-сборка и CI.

## Что сделано с ИИ

- **Дерево** — сгенерировано с ИИ (`mkdir`/`touch`), проверено вручную (`tree` — 23 папки, 66 файлов).
- **Файлы** — первично с ИИ, **каждый проверен**. Правил: потерянный импорт `AsyncSession` (NameError), лишний бэктик в `llm.py` (SyntaxError), конфликт event loop в тестах (починил `NullPool`), неверное ожидание `pytest.raises` в тесте воркера (воркер не пробрасывает — ставит `failed`).
- **Готов объяснить любой фрагмент.**

## Git

Conventional Commits + Gitmoji: `✨ feat(backend)`, `🐛 fix(worker)`, `✅ test`, `🗃️ feat(db)`, `🔧 chore`.

## Что не успел

WebSocket (polling достаточно), аутентификация (не в ТЗ), outbox для enqueue (сейчас `commit → enqueue`, при падении — запись остаётся `queued`), watchdog для «застрявших» `processing`, E2E-тесты, 100% покрытие.

## Улучшения для прода (и почему не сейчас)

1. **Celery вместо ARQ** — проще масштабировать (очереди, приоритеты, Flower, `acks_late`). Сейчас ARQ достаточно и честно закрывает ТЗ.
2. **pnpm вместо npm** — кеш, строгость к `package.json`, меньше `node_modules`. Сейчас npm — дефолт, меньше рисков в Docker.
3. **Pinia** — единое состояние, devtools. Сейчас один composable на одну страницу — Pinia была бы лишней.
4. **Idempotency-Key** на `POST` — защита от дублей при двойном клике.
5. **Триггер на `updated_at`** — сейчас `onupdate` на ORM, в проде — на БД.

## Бонусы

LLM-категория (мок + реальный вызов с фолбэком), CI (ruff + pytest + eslint + build), `/metrics` + `/health` (БД + Redis). Подробности — в коде.