# Deployment

DevPilot AI has not been deployed anywhere. This page describes how to do it, and what to check first.

## Build

```powershell
docker build -f infrastructure/docker/api.Dockerfile -t devpilot-api .
docker build -f infrastructure/docker/web.Dockerfile --build-arg API_URL=http://api:8000 -t devpilot-web .
```

The API image also runs the worker (`python -m app.worker`) and the migrations (`alembic upgrade head`).

## Before you open it to others

- [ ] `ENVIRONMENT=production`, `WEB_URL` with https, a new `SECRET_KEY` of at least 32 random characters
- [ ] No `DEMO_USER_PASSWORD`. Never run the seed step. The `migrate` service in `docker-compose.yml` does, so do not use that file for production
- [ ] `EMAIL_PROVIDER=smtp` with a working sender
- [ ] TLS at the load balancer or in Nginx
- [ ] `TRUSTED_PROXIES` contains exactly the addresses of your proxy. Otherwise rate limits count the proxy as one visitor
- [ ] Secrets come from a secret store, not from files in the image
- [ ] Database backups, and one test of restoring them
- [ ] A spending limit at the AI provider, and an `AI_DAILY_RUN_LIMIT` that fits it
- [ ] A decision on who may register. Registration is open

## A layout for AWS

| Part | Service |
| --- | --- |
| Website, API, worker | ECS on Fargate, one service each. Images in ECR |
| Entry | Application Load Balancer with a certificate. `/api/*` to the API, the rest to the website |
| Database | RDS for PostgreSQL in private subnets |
| Redis | ElastiCache in private subnets |
| Secrets | Secrets Manager, passed as environment variables |
| Logs | CloudWatch |
| Migrations | A one-off ECS task before each release |

This is a plan. The repository has no Terraform or CloudFormation, and nothing here was tested on AWS.

## Health checks

`GET /api/v1/health/live` says that the process runs. `GET /api/v1/health/ready` answers 503 when the database or Redis is missing, and shows whether a worker is active.
