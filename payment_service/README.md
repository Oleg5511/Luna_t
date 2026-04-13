# Payment service

Асинхронный сервис процессинга платежей: REST API (FastAPI), PostgreSQL, RabbitMQ (FastStream), outbox, webhook с повторными попытками.

## Запуск (Docker)

Нужна внешняя сеть Docker `luna-net` 

```bash
docker network create luna-net
docker compose up --build -d
```

Сервисы: `payment_postgres`, `rabbitmq`, `payment-service` (API), `payment-consumer` (обработчик очереди `payments.new`).

API по умолчанию: `http://localhost:8010`. 
Документация swagegr '/payment_service/api/openapi#/' если в переменных среды IS_DEBUG=TRUE
