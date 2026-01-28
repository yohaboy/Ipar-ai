# 🚀 Quick Start Guide - Telegram-Like Group Chat

Get your production-ready chat system running in **5 minutes**!

---

## ⚡ Super Quick Start (Local Development)

### 1. Prerequisites Check
```bash
# Check Python version (need 3.11+)
python3 --version

# Check if Redis is running
redis-cli ping  # Should return "PONG"

# If Redis not installed:
# Ubuntu/Debian: sudo apt-get install redis-server
# macOS: brew install redis
```

### 2. Setup Backend
```bash
cd /home/mcjohn/Projects/starter/backend

# Activate virtual environment
source venv/bin/activate

# Copy environment file
cp .env.example .env

# Edit .env - Set these minimum variables:
# DATABASE_URL=your-neon-postgresql-url
# REDIS_URL=redis://localhost:6379/0
# SECRET_KEY=$(openssl rand -hex 32)
# OPENAI_API_KEY=your-openai-key

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload
```

### 3. Test It!
```bash
# Open browser to:
http://localhost:8000/docs

# Or test with curl:
curl http://localhost:8000/health
```

**✅ Done! Your server is running!**

---

## 🎯 Common Tasks

### Create a User
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "SecurePass123!",
    "date_of_birth": "1990-01-15"
  }'
```

### Login and Get Token
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "SecurePass123!"
  }'

# Save the access_token from response
export TOKEN="your-token-here"
```

### Create a Group Chat
```bash
curl -X POST http://localhost:8000/api/v1/chats/group \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "My First Group",
    "agent_ids": [1, 2, 3]
  }'
```

### Send a Message
```bash
curl -X POST http://localhost:8000/api/v1/chats/1/messages \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "content": "Hello everyone! @Agent_Alice"
  }'
```

### Connect via WebSocket (JavaScript)
```javascript
const ws = new WebSocket(`ws://localhost:8000/api/v1/ws?token=${TOKEN}`);

ws.onopen = () => {
  // Subscribe to chat
  ws.send(JSON.stringify({ action: 'subscribe', chat_id: 1 }));
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('Received:', message);
};
```

---

## 🐳 Docker Quick Start

### Option 1: Docker Compose (Easiest)
```bash
cd /home/mcjohn/Projects/starter

# Create .env file
cat > backend/.env << EOF
DATABASE_URL=postgresql+asyncpg://postgres:postgres@postgres:5432/chatdb
REDIS_URL=redis://redis:6379/0
SECRET_KEY=$(openssl rand -hex 32)
OPENAI_API_KEY=your-key-here
EOF

# Start everything
docker-compose up -d

# Check logs
docker-compose logs -f

# Access at http://localhost:8000
```

### Option 2: Docker (Backend Only)
```bash
cd /home/mcjohn/Projects/starter/backend

# Build image
docker build -t telegram-chat-api .

# Run container
docker run -d \
  --name chat-api \
  -p 8000:8000 \
  -e DATABASE_URL="your-db-url" \
  -e REDIS_URL="redis://host.docker.internal:6379/0" \
  -e SECRET_KEY="your-secret" \
  telegram-chat-api

# View logs
docker logs -f chat-api
```

---

## 🌐 Production Deployment

### Deploy to Render.com (Free Tier)

1. **Create Render Account**: https://render.com

2. **Create PostgreSQL Database**:
   - New → PostgreSQL
   - Copy connection string

3. **Create Redis Instance**:
   - New → Redis
   - Copy connection string

4. **Create Web Service**:
   - New → Web Service
   - Connect GitHub repo
   - Build Command: `pip install -r requirements.txt && alembic upgrade head`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Add Environment Variables:
     ```
     DATABASE_URL=your-postgres-url
     REDIS_URL=your-redis-url
     SECRET_KEY=random-secret-key
     OPENAI_API_KEY=your-ai-key
     ```

5. **Deploy**: Click "Create Web Service"

**✅ Live in 5 minutes!**

### Deploy to Railway.app

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize project
cd /home/mcjohn/Projects/starter/backend
railway init

# Add PostgreSQL
railway add postgresql

# Add Redis
railway add redis

# Set environment variables
railway variables set SECRET_KEY=$(openssl rand -hex 32)
railway variables set OPENAI_API_KEY=your-key

# Deploy
railway up
```

---

## 🔧 Troubleshooting

### Server Won't Start
```bash
# Check if port 8000 is in use
lsof -i :8000

# Kill process if needed
kill -9 $(lsof -t -i:8000)

# Check Python version
python3 --version  # Must be 3.11+

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Database Connection Error
```bash
# Test connection
python check_db.py

# Check if DATABASE_URL is set
echo $DATABASE_URL

# Verify PostgreSQL is running
psql $DATABASE_URL -c "SELECT 1"
```

### Redis Connection Error
```bash
# Test Redis
redis-cli ping

# Start Redis if not running
sudo systemctl start redis-server

# Check Redis URL
echo $REDIS_URL
```

### Migration Issues
```bash
# Check current version
alembic current

# Reset migrations (CAUTION: deletes data)
alembic downgrade base
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "description"
```

### WebSocket Won't Connect
```bash
# Test with wscat
npm install -g wscat
wscat -c "ws://localhost:8000/api/v1/ws?token=YOUR_TOKEN"

# Check CORS settings in .env
BACKEND_CORS_ORIGINS=["http://localhost:3000"]

# Check Nginx config (if using)
nginx -t
```

---

## 📊 Monitoring

### Check System Health
```bash
# Health endpoint
curl http://localhost:8000/health

# Metrics (if Prometheus enabled)
curl http://localhost:8000/metrics

# Active WebSocket connections
redis-cli keys "ws:connections:*"

# Database connections
psql $DATABASE_URL -c "SELECT count(*) FROM pg_stat_activity"
```

### View Logs
```bash
# Docker
docker-compose logs -f api

# Kubernetes
kubectl logs -f deployment/telegram-chat-api

# Local file
tail -f logs/app.log | jq
```

---

## 🎓 Next Steps

1. **Read Full Documentation**:
   - [TELEGRAM_ARCHITECTURE.md](./TELEGRAM_ARCHITECTURE.md) - System design
   - [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) - API reference
   - [PRODUCTION_SETUP.md](./PRODUCTION_SETUP.md) - Deployment guide

2. **Test the API**:
   - Visit http://localhost:8000/docs
   - Try the interactive Swagger UI

3. **Scale Horizontally**:
   - See [PRODUCTION_SETUP.md](./PRODUCTION_SETUP.md#horizontal-scaling)

4. **Add Monitoring**:
   - Set up Prometheus + Grafana
   - Configure Sentry for errors

5. **Customize**:
   - Add your AI agents
   - Customize personalities
   - Add custom features

---

## 💡 Pro Tips

### Development
```bash
# Auto-reload on code changes
uvicorn app.main:app --reload

# Enable debug logging
export DEBUG=True
export LOG_LEVEL=DEBUG

# Run tests
pytest -v

# Check code quality
black app/
ruff check app/
```

### Performance
```bash
# Use Gunicorn in production
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker

# Monitor with htop
htop

# Check database performance
psql $DATABASE_URL -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10"
```

### Security
```bash
# Generate secure secret key
openssl rand -hex 32

# Check for security issues
pip install safety
safety check

# Update dependencies
pip list --outdated
pip install --upgrade package-name
```

---

## 🆘 Getting Help

### Resources
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Architecture**: [TELEGRAM_ARCHITECTURE.md](./TELEGRAM_ARCHITECTURE.md)
- **Full Setup**: [PRODUCTION_SETUP.md](./PRODUCTION_SETUP.md)

### Common Issues
1. **Port already in use**: Change port with `--port 8001`
2. **Database connection failed**: Check DATABASE_URL
3. **Redis connection failed**: Ensure Redis is running
4. **Migration failed**: Check database permissions
5. **WebSocket won't connect**: Check CORS settings

---

## ✅ Quick Checklist

Before deploying to production:

- [ ] Change `SECRET_KEY` to random value
- [ ] Set `DEBUG=False`
- [ ] Configure production database (Neon/RDS)
- [ ] Set up Redis (Redis Cloud/ElastiCache)
- [ ] Configure SSL/TLS
- [ ] Set up monitoring (Sentry/Prometheus)
- [ ] Configure backups
- [ ] Test load capacity
- [ ] Set up CI/CD
- [ ] Review security settings

---

**Ready to build amazing chat experiences!** 🚀

For detailed information, see the full documentation in the project root.
