# webhook-check-bot

Простой Telegram-бот для тестирования webhook на платформе `bothost.ru`.
Подходит как минимальный проверочный проект: быстро убедиться, что URL, порт и переменные окружения настроены корректно.

## Для Bothost.ru

Этот бот сделан именно как тестовый стенд для деплоя на `bothost.ru`:

- токен бота и секрет webhook берутся из переменных окружения
- сервер слушает `0.0.0.0` и `PORT` (важно для контейнера)
- endpoint для Telegram webhook: `/webhook`

Полезные разделы документации Bothost:

- [Документация Bothost](https://bothost.ru/docs/)
- [Переменные окружения](https://bothost.ru/docs/environment-variables)
- [Домены и порты](https://bothost.ru/docs/domains-and-ports)
- [Веб-приложения и домены](https://bothost.ru/docs/web-apps-domains)

## Что делает

- Поднимает HTTP-сервер на `PORT` (по умолчанию `8080`)
- Принимает POST на `/webhook`
- Логирует весь входящий JSON в stdout
- Отвечает пользователю в Telegram сообщением `Webhook работает`
- Имеет health endpoint: `GET /health`

## Файлы

- `bot.py` — основной скрипт (без внешних зависимостей)
- `.env.example` — пример переменных окружения

## Переменные окружения

- `BOT_TOKEN` — токен Telegram-бота (обязательно для ответа в чат)
- `WEBHOOK_SECRET` — секрет для заголовка `X-Telegram-Bot-Api-Secret-Token` (рекомендуется)
- `HOST` — адрес бинда, по умолчанию `0.0.0.0`
- `PORT` — порт, по умолчанию `8080`

## Локальный запуск

```bash
python bot.py
```

Сервер поднимется на `http://0.0.0.0:8080`.

## Установка webhook в Telegram

После того как бот доступен по публичному HTTPS URL:

```bash
python bot.py --set-webhook https://your-domain-or-bothost-url
```

Скрипт вызовет Telegram API:

- `setWebhook` на `https://.../webhook`
- передаст `secret_token`, если задан `WEBHOOK_SECRET`

## Проверка

1. Отправь боту любое сообщение в Telegram.
2. Убедись, что:
   - в логах есть `Webhook received`
   - бот ответил сообщением `Webhook работает ✅`

Если ответа нет:
- проверь, что webhook в Telegram установлен на правильный URL
- проверь, что путь именно `/webhook`
- проверь, что `WEBHOOK_SECRET` совпадает (если используется)
