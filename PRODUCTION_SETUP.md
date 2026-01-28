# 🚀 Production Setup & Deployment Guide

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Local Development Setup](#local-development-setup)
3. [Database Setup](#database-setup)
4. [Redis Setup](#redis-setup)
5. [Running the Application](#running-the-application)
6. [Production Deployment](#production-deployment)
7. [Horizontal Scaling](#horizontal-scaling)
8. [Monitoring & Logging](#monitoring--logging)
9. [Testing](#testing)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

- **Python 3.11+**
- **PostgreSQL 14+** (or Neon PostgreSQL account)
- **Redis 6+** (required for horizontal scaling)
- **Node.js 18+** (for frontend)
- **Docker & Docker Compose** (optional, for containerized deployment)

---

## Local Development Setup

### 1. Clone and Setup Backend

```bash
cd /home/mcjohn/Projects/starter/backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your configuration
nano .env
```

**Required Environment Variables:**

```bash
# Database (Neon PostgreSQL)
DATABASE_URL=postgresql+asyncpg://user:password@host:port/dbname?sslmode=require

# Redis (Required for production)
REDIS_URL=redis://localhost:6379/0

# JWT Secret (Generate a secure key)
SECRET_KEY=$(openssl rand -hex 32)

# AI Provider (OpenRouter or OpenAI)
OPENAI_API_KEY=your-api-key-here
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_MODEL=google/gemini-2.0-flash-exp:free

# Instance ID (for multi-instance deployments)
INSTANCE_ID=api_1
```

---

## Database Setup

### Option 1: Neon PostgreSQL (Recommended for Production)

1. **Create Neon Account**: https://neon.tech
2. **Create a new project**
3. **Copy connection string**:
   ```
   postgresql://user:password@ep-xxx.region.aws.neon.tech/dbname?sslmode=require
   ```
4. **Update DATABASE_URL** in `.env`:
   ```bash
   DATABASE_URL=postgresql+asyncpg://user:password@ep-xxx.region.aws.neon.tech/dbname?sslmode=require
   ```

### Option 2: Local PostgreSQL

```bash
# Install PostgreSQL
sudo apt-get install postgresql postgresql-contrib

# Create database
sudo -u postgres createdb telegram_chat_db

# Create user
sudo -u postgres psql
postgres=# CREATE USER chatuser WITH PASSWORD 'yourpassword';
postgres=# GRANT ALL PRIVILEGES ON DATABASE telegram_chat_db TO chatuser;
postgres=# \q

# Update .env
DATABASE_URL=postgresql+asyncpg://chatuser:yourpassword@localhost:5432/telegram_chat_db
```

### Run Migrations

```bash
cd /home/mcjohn/Projects/starter/backend
source venv/bin/activate

# Run all migrations
alembic upgrade head

# Verify tables were created
python check_db.py
```

---

## Redis Setup

### Option 1: Local Redis

```bash
# Install Redis
sudo apt-get install redis-server

# Start Redis
sudo systemctl start redis-server
sudo systemctl enable redis-server

# Test connection
redis-cli ping  # Should return "PONG"

# Update .env
REDIS_URL=redis://localhost:6379/0
```

### Option 2: Redis Cloud (Recommended for Production)

1. **Create account**: https://redis.com/try-free/
2. **Create database**
3. **Copy connection URL**:
   ```
   redis://default:password@redis-12345.c123.us-east-1-2.ec2.cloud.redislabs.com:12345
   ```
4. **Update .env**:
   ```bash
   REDIS_URL=redis://default:password@redis-12345.c123.us-east-1-2.ec2.cloud.redislabs.com:12345
   ```

### Option 3: Docker Redis

```bash
docker run -d --name redis -p 6379:6379 redis:7-alpine
```

---

## Running the Application

### Development Mode

```bash
cd /home/mcjohn/Projects/starter/backend
source venv/bin/activate

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Server will be available at:**
- REST API: http://localhost:8000
- WebSocket: ws://localhost:8000/api/v1/ws
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### Production Mode

```bash
# Install production server
pip install gunicorn

# Run with Gunicorn + Uvicorn workers
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 120 \
  --keep-alive 5 \
  --access-logfile - \
  --error-logfile -
```

---

## Production Deployment

### Option 1: Docker Compose (Recommended)

Create `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  # PostgreSQL (optional if using Neon)
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: telegram_chat
      POSTGRES_USER: chatuser
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U chatuser"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis
  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5

  # FastAPI Instance 1
  api_1:
    build: ./backend
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=redis://redis:6379/0
      - SECRET_KEY=${SECRET_KEY}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - INSTANCE_ID=api_1
    depends_on:
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # FastAPI Instance 2
  api_2:
    build: ./backend
    environment:
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=redis://redis:6379/0
      - SECRET_KEY=${SECRET_KEY}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - INSTANCE_ID=api_2
    depends_on:
      redis:
        condition: service_healthy

  # Nginx Load Balancer
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - api_1
      - api_2

volumes:
  postgres_data:
  redis_data:
```

**Deploy:**

```bash
# Build and start
docker-compose -f docker-compose.prod.yml up -d

# View logs
docker-compose -f docker-compose.prod.yml logs -f

# Scale API instances
docker-compose -f docker-compose.prod.yml up -d --scale api_1=3 --scale api_2=3
```

### Option 2: Kubernetes

Create `k8s/deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: telegram-chat-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: telegram-chat-api
  template:
    metadata:
      labels:
        app: telegram-chat-api
    spec:
      containers:
      - name: api
        image: your-registry/telegram-chat-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: database-url
        - name: REDIS_URL
          value: "redis://redis-service:6379/0"
        - name: INSTANCE_ID
          valueFrom:
            fieldRef:
              fieldPath: metadata.name
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: telegram-chat-api
spec:
  selector:
    app: telegram-chat-api
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

**Deploy:**

```bash
kubectl apply -f k8s/
kubectl get pods
kubectl logs -f deployment/telegram-chat-api
```

---

## Horizontal Scaling

### Nginx Load Balancer Configuration

Create `nginx.conf`:

```nginx
events {
    worker_connections 4096;
}

http {
    upstream fastapi_backend {
        least_conn;
        server api_1:8000 max_fails=3 fail_timeout=30s;
        server api_2:8000 max_fails=3 fail_timeout=30s;
        server api_3:8000 max_fails=3 fail_timeout=30s;
    }

    # WebSocket connection upgrade
    map $http_upgrade $connection_upgrade {
        default upgrade;
        '' close;
    }

    server {
        listen 80;
        server_name your-domain.com;

        # Redirect HTTP to HTTPS
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name your-domain.com;

        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;

        # WebSocket endpoint
        location /api/v1/ws {
            proxy_pass http://fastapi_backend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection $connection_upgrade;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # WebSocket timeouts
            proxy_read_timeout 86400s;
            proxy_send_timeout 86400s;
        }

        # REST API endpoints
        location /api {
            proxy_pass http://fastapi_backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # Health check
        location /health {
            proxy_pass http://fastapi_backend;
        }
    }
}
```

### Scaling Checklist

- ✅ **Redis configured**: All instances must connect to same Redis
- ✅ **Unique INSTANCE_ID**: Each instance needs unique identifier
- ✅ **Shared database**: All instances connect to same PostgreSQL
- ✅ **Load balancer**: Nginx or cloud load balancer configured
- ✅ **Session stickiness**: Not required (stateless design)
- ✅ **Health checks**: Configured for auto-recovery

---

## Monitoring & Logging

### Prometheus Metrics

Add to `requirements.txt`:
```
prometheus-client==0.19.0
```

Enable in `.env`:
```bash
PROMETHEUS_ENABLED=true
```

**Metrics endpoint**: http://localhost:8000/metrics

### Sentry Error Tracking

Add to `requirements.txt`:
```
sentry-sdk[fastapi]==1.40.0
```

Configure in `.env`:
```bash
SENTRY_DSN=https://xxx@xxx.ingest.sentry.io/xxx
```

### Structured Logging

Logs are output in JSON format for easy parsing:

```json
{
  "timestamp": "2026-01-28T04:00:00Z",
  "level": "INFO",
  "logger": "app.api.chats",
  "message": "message_sent",
  "chat_id": 123,
  "sender_id": 456,
  "instance_id": "api_1"
}
```

**View logs:**
```bash
# Docker
docker-compose logs -f api_1

# Kubernetes
kubectl logs -f deployment/telegram-chat-api

# Local
tail -f logs/app.log | jq
```

---

## Testing

### Unit Tests

```bash
cd /home/mcjohn/Projects/starter/backend
source venv/bin/activate

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_chats.py -v
```

### Integration Tests

```bash
# Start test database
docker run -d --name test-postgres -p 5433:5432 -e POSTGRES_PASSWORD=test postgres:15

# Run integration tests
pytest tests/integration/ -v
```

### Load Testing

```bash
# Install locust
pip install locust

# Run load test
locust -f tests/load_test.py --host=http://localhost:8000
```

---

## Troubleshooting

### Database Connection Issues

```bash
# Test database connection
python check_db.py

# Check PostgreSQL logs
sudo tail -f /var/log/postgresql/postgresql-15-main.log

# Verify connection string
psql "postgresql://user:pass@host:port/dbname?sslmode=require"
```

### Redis Connection Issues

```bash
# Test Redis connection
redis-cli -h localhost -p 6379 ping

# Check Redis logs
docker logs redis

# Monitor Redis
redis-cli monitor
```

### WebSocket Connection Issues

```bash
# Test WebSocket connection
wscat -c "ws://localhost:8000/api/v1/ws?token=YOUR_JWT_TOKEN"

# Check Nginx WebSocket config
nginx -t
sudo tail -f /var/log/nginx/error.log
```

### Migration Issues

```bash
# Check current migration version
alembic current

# View migration history
alembic history

# Rollback one migration
alembic downgrade -1

# Force migration
alembic stamp head
alembic upgrade head
```

### Performance Issues

```bash
# Check database query performance
# Add to PostgreSQL config: log_min_duration_statement = 1000

# Monitor Redis memory
redis-cli info memory

# Check API response times
curl -w "@curl-format.txt" -o /dev/null -s http://localhost:8000/api/v1/chats
```

---

## Production Checklist

Before going to production:

- [ ] Change `SECRET_KEY` to a secure random value
- [ ] Set `DEBUG=False`
- [ ] Configure SSL/TLS certificates
- [ ] Set up database backups
- [ ] Configure Redis persistence (AOF or RDB)
- [ ] Set up monitoring (Prometheus + Grafana)
- [ ] Configure error tracking (Sentry)
- [ ] Set up log aggregation (ELK or Loki)
- [ ] Configure rate limiting
- [ ] Set up CI/CD pipeline
- [ ] Configure auto-scaling rules
- [ ] Set up health checks
- [ ] Configure firewall rules
- [ ] Set up DDoS protection
- [ ] Configure CORS properly
- [ ] Review and test disaster recovery plan

---

## Support

For issues or questions:
- Check logs: `docker-compose logs -f`
- Review documentation: `/docs` endpoint
- Check health: `/health` endpoint

---

**Built for production-ready, scalable Telegram-like group chat** 🚀
