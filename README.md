# Vibe Parts — агрегатор автозапчастей (Беларусь)

**Репозиторий:** https://github.com/tolkachev14881488-beep/by-parts-aggregator

Современный веб-интерфейс: тёмная тема, карточки результатов, поиск одной строкой.

Сервис ищет детали по **марке**, **модели** и **названию** в магазинах:

- [Армтек](https://armtek.by/)
- [DaviNaGaz](https://davinagaz.by/)
- [AMK1](https://amk1.by/)
- [Motorex](https://motorex.by/)

Для каждой позиции возвращаются цена, наличие, срок поставки и **`product_url`** — ссылка на карточку товара в магазине.

## Быстрый старт

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
playwright install chromium

cp .env.example .env
# опционально: LLM_API_KEY для AI-навигации по сайтам

uvicorn app.main:app --reload
```

Откройте http://127.0.0.1:8000 — веб-форма поиска.

## API

| Метод | Описание |
|-------|----------|
| `POST /api/v1/search` | Синхронный поиск |
| `POST /api/v1/search/async` | Создать задачу, вернуть `job_id` |
| `GET /api/v1/search/{job_id}` | Статус и результат |

Пример — **одной строкой** (рекомендуется):

```json
{
  "query": "опель астра g 2012 клапанная крышка",
  "city": "Гомель"
}
```

Или отдельными полями:

```json
{
  "brand": "Volkswagen",
  "model": "Polo",
  "year": 2015,
  "part_name": "тормозные колодки передние",
  "city": "Гомель"
}
```

## Режимы работы

- **Без `LLM_API_KEY`**: скриптовый поиск (Playwright) — поисковые URL и эвристики по ссылкам на карточки.
- **С `LLM_API_KEY`**: гибрид LLM + Playwright — модель планирует клики, затем извлекает офферы; при сбое — fallback на скрипты.

## Docker

```bash
docker compose up --build
```

## Публикация / деплой

### GitHub

Репозиторий инициализирован локально. После `git push` в GitHub Actions запускаются unit-тесты (см. `.github/workflows/ci.yml`).

### Render (Docker)

1. Создайте Web Service на [render.com](https://render.com), подключите репозиторий.
2. Render подхватит `render.yaml` или укажите Dockerfile.
3. Добавьте секрет `LLM_API_KEY` (опционально) в Environment.

### Локально одной командой (Windows)

```powershell
.\run.ps1
```

### Публичный URL (пока запущен `publish.ps1`)

Скрипт поднимает API и туннель Cloudflare (бесплатно, без аккаунта). Ссылка сохраняется в `PUBLIC_URL.txt`.

```powershell
.\publish.ps1
```

Ссылка появится в `PUBLIC_URL.txt` и откроется в браузере (Cloudflare Quick Tunnel).

**Постоянный хостинг (рекомендуется):** [Render](https://render.com) → **New Web Service** → репозиторий `by-parts-aggregator` → Blueprint `render.yaml` (Docker + Playwright).  
Или Fly.io: `flyctl launch` (см. `fly.toml`).

## Тесты

```bash
pytest tests/ -q
```

## Эталонные запросы для проверки

1. `опель астра g 2012 клапанная крышка`  
2. `volkswagen polo тормозные колодки передние`  
3. `lada vesta масляный фильтр`  

## Ограничения

- Публичный доступ без B2B-логинов; структура сайтов может меняться.
- Скорость: до ~90 с на магазин, 4 магазина параллельно.
- Данные с сайтов — справочные, не оферта.
