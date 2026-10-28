# User Service local development

The `dev-local` profile uses PostgreSQL for persistence and RabbitMQ for account-deletion
events. Azure Service Bus remains available for cloud configuration but is not used by the local
profile.

## Start the local dependencies

From the repository root:

```bash
docker compose -f infrastructure/docker/compose.yml up -d project-postgres rabbitmq
```

To build and start User Service with those dependencies:

```bash
docker compose -f infrastructure/docker/compose.yml up --build -d user-service
```

User Service waits for PostgreSQL and RabbitMQ health checks before starting.

## RabbitMQ access

The default local endpoints are:

- AMQP: `localhost:5672`
- Management UI: `http://localhost:15672`
- Username: `garage`
- Password: `garage`

Override the defaults before starting Compose when necessary:

```bash
export RABBITMQ_USERNAME=my-user
export RABBITMQ_PASSWORD=my-password
export RABBITMQ_AMQP_PORT=5673
export RABBITMQ_MANAGEMENT_PORT=15673
```

RabbitMQ data is stored in the `rabbitmq-data` Docker volume and survives ordinary container
restarts.

## Account-deletion messaging

The local profile enables outbox publishing through RabbitMQ. Its defaults are:

- Exchange: `garage.account-deletion`
- Queue: `account-deletion`
- Routing key: `account.deletion.requested`

The exchange and queue are durable, and published messages use persistent delivery mode. Use the
RabbitMQ management UI to inspect the exchange, binding, queue depth, and queued messages.

The names can be overridden with:

```bash
export ACCOUNT_DELETION_RABBITMQ_EXCHANGE=my.account-deletion
export ACCOUNT_DELETION_RABBITMQ_QUEUE=my-account-deletion
export ACCOUNT_DELETION_RABBITMQ_ROUTING_KEY=my.account.deletion.requested
```

To run User Service locally without publishing the outbox, set:

```bash
export ACCOUNT_DELETION_OUTBOX_ENABLED=false
```

Deletion requests still create transactional outbox rows while publishing is disabled.

## Stop the services

```bash
docker compose -f infrastructure/docker/compose.yml stop user-service rabbitmq project-postgres
```

## Tests

Unit and configuration tests do not require RabbitMQ. The RabbitMQ integration test uses
Testcontainers and runs only when Docker is available:

```bash
cd backend/user-service
./mvnw -Dtest=RabbitMqOutboxMessagePublisherIT test
```
