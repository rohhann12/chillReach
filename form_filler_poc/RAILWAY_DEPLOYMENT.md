# Railway Deployment Guide for Form Filler POC

This guide will help you deploy the entire form_filler_poc application to Railway for testing.

## Prerequisites

1. **Railway Account**: Sign up at [railway.app](https://railway.app)
2. **GitHub Repository**: Your code should be in a GitHub repo (Railway connects via GitHub)
3. **API Keys**: You'll need:
   - `GEMINI_API_KEY` (or OpenAI/Anthropic)
   - `CHROMA_API_KEY`, `CHROMA_TENANT`, `CHROMA_DATABASE` (if using ChromaDB Cloud)
   - Or use local ChromaDB (persists in Railway volume)

---

## Deployment Options

### Option 1: Deploy as Separate Services (Recommended)

Railway works best when you deploy each service separately. This gives you:
- Independent scaling
- Better resource management
- Easier debugging

#### Step 1: Create New Project

1. Go to [Railway Dashboard](https://railway.app/dashboard)
2. Click **"New Project"**
3. Select **"Deploy from GitHub repo"**
4. Choose your repository

#### Step 2: Add Redis Service

1. In your Railway project, click **"+ New"**
2. Select **"Database"** → **"Add Redis"**
3. Railway will automatically create a Redis instance
4. Note the `REDIS_URL` from the service variables (you'll need this)

#### Step 3: Deploy API Service

1. Click **"+ New"** → **"GitHub Repo"** (or use existing)
2. Select your repository
3. Set the **Root Directory** to `form_filler_poc`
4. Railway will detect the Dockerfile automatically

**Configure Environment Variables:**
```
PYTHONUNBUFFERED=1
GEMINI_API_KEY=your_gemini_api_key
CHROMA_API_KEY=your_chroma_key (if using cloud)
CHROMA_TENANT=your_tenant (if using cloud)
CHROMA_DATABASE=your_database (if using cloud)
BROWSER_HEADLESS=true
REDIS_URL=${{Redis.REDIS_URL}}  # Reference the Redis service
PORT=8001
```

**Configure Service:**
- **Start Command**: `uvicorn form_filler_poc.api:app --host 0.0.0.0 --port $PORT`
- **Health Check Path**: `/health`

#### Step 4: Deploy Worker Service

1. Click **"+ New"** → **"GitHub Repo"**
2. Select the same repository
3. Set **Root Directory** to `form_filler_poc`
4. **Important**: Use the same Dockerfile but different start command

**Configure Environment Variables:**
```
PYTHONUNBUFFERED=1
GEMINI_API_KEY=your_gemini_api_key
CHROMA_API_KEY=your_chroma_key
CHROMA_TENANT=your_tenant
CHROMA_DATABASE=your_database
BROWSER_HEADLESS=true
REDIS_URL=${{Redis.REDIS_URL}}
```

**Configure Service:**
- **Start Command**: `python -m form_filler_poc.scripts.cli run --continuous`
- **No Health Check** (worker doesn't expose HTTP)

#### Step 5: Add Persistent Volume (for SQLite & ChromaDB)

1. In your API service, go to **"Settings"** → **"Volumes"**
2. Click **"Add Volume"**
3. Set mount path: `/app/data`
4. This will persist your SQLite database and ChromaDB data

**Repeat for Worker service** (mount the same volume if needed, or use separate volumes)

---

### Option 2: Deploy with Docker Compose (Alternative)

Railway also supports Docker Compose, but it's less flexible:

1. Create a new project
2. Add a service from GitHub
3. Railway will detect `docker-compose.yml`
4. Configure environment variables in Railway dashboard

**Note**: Railway's Docker Compose support is more limited. Option 1 is recommended.

---

## Environment Variables Setup

### Required Variables

Add these in Railway dashboard for each service:

#### API Service:
```bash
# LLM Configuration
GEMINI_API_KEY=your_key_here
# or
OPENAI_API_KEY=your_key_here
# or
ANTHROPIC_API_KEY=your_key_here

# Model Selection
DEFAULT_MODEL=gemini-2.0-flash
DEFAULT_PROVIDER=google

# ChromaDB (if using cloud)
CHROMA_API_KEY=your_key
CHROMA_TENANT=your_tenant
CHROMA_DATABASE=your_database

# Browser
BROWSER_HEADLESS=true

# Redis (automatically set if you reference Redis service)
REDIS_URL=${{Redis.REDIS_URL}}

# Port (Railway sets this automatically)
PORT=8001
```

#### Worker Service:
```bash
# Same as API service, but no PORT needed
GEMINI_API_KEY=your_key_here
CHROMA_API_KEY=your_key
CHROMA_TENANT=your_tenant
CHROMA_DATABASE=your_database
BROWSER_HEADLESS=true
REDIS_URL=${{Redis.REDIS_URL}}
```

### Using Railway's Variable References

Railway allows you to reference other services:
- `${{Redis.REDIS_URL}}` - Gets Redis URL from Redis service
- `${{Postgres.DATABASE_URL}}` - If you add PostgreSQL later

---

## Updating Redis Connection

The app currently defaults to `redis://localhost:6379`. To use Railway's Redis:

1. **Option A**: Set `REDIS_URL` environment variable (Railway will provide this)
2. **Option B**: Update the code to read from environment (recommended)

The code already supports this - just make sure `REDIS_URL` is set in Railway.

---

## Testing the Deployment

### 1. Check API Health

```bash
curl https://your-app.railway.app/health
```

Should return:
```json
{"status": "healthy", "service": "form-filler", "version": "0.2.0"}
```

### 2. Test Authentication

```bash
curl -X POST https://your-app.railway.app/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "test123"}'
```

### 3. Check Worker Logs

In Railway dashboard:
1. Go to Worker service
2. Click **"View Logs"**
3. You should see: `[Worker] Starting job application worker...`

### 4. Test Job Queue

```bash
# Add jobs to queue
curl -X POST https://your-app.railway.app/api/users/apply-queue \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"job_ids": ["job-1", "job-2"]}'
```

---

## Monitoring & Logs

### View Logs

1. Go to Railway Dashboard
2. Click on your service
3. Click **"Deployments"** → Select deployment → **"View Logs"**

### Monitor Resources

- Railway dashboard shows CPU, Memory, Network usage
- Set up alerts in **Settings** → **Notifications**

---

## Troubleshooting

### Issue: Worker not processing jobs

**Check:**
1. Worker logs for errors
2. Redis connection (check `REDIS_URL` is set)
3. Worker is running (check logs show "Worker started")

### Issue: API can't connect to Redis

**Solution:**
1. Verify Redis service is running
2. Check `REDIS_URL` environment variable
3. Ensure service references are correct: `${{Redis.REDIS_URL}}`

### Issue: Database not persisting

**Solution:**
1. Add a volume to API service
2. Mount at `/app/data`
3. Restart the service

### Issue: Playwright browser errors

**Solution:**
- The Dockerfile already includes Playwright
- Ensure `BROWSER_HEADLESS=true` is set
- Check service has enough memory (at least 2GB)

---

## Cost Estimation

### Railway Pricing (as of 2024)

- **Hobby Plan**: $5/month
  - $5 credit included
  - Pay-as-you-go after credit
  
- **Pro Plan**: $20/month
  - $20 credit included
  - Better resource limits

### Resource Usage

- **API Service**: ~512MB RAM, minimal CPU
- **Worker Service**: ~1-2GB RAM (Playwright needs memory)
- **Redis**: ~256MB RAM
- **Storage**: ~1GB for database + ChromaDB

**Estimated Monthly Cost**: $5-15/month (Hobby plan should cover testing)

---

## Next Steps

1. ✅ Deploy to Railway
2. ✅ Test all endpoints
3. ✅ Monitor worker processing
4. ✅ Set up custom domain (optional)
5. ✅ Configure production environment variables
6. ✅ Set up monitoring/alerts

---

## Production Considerations

For production deployment:

1. **Use ChromaDB Cloud** instead of local storage
2. **Add PostgreSQL** for better database performance
3. **Set up backups** for volumes
4. **Configure custom domain** with SSL
5. **Set resource limits** to prevent overages
6. **Enable monitoring** and alerts
7. **Use Railway's private networking** for service communication

---

## Support

- Railway Docs: https://docs.railway.app
- Railway Discord: https://discord.gg/railway
- Railway Status: https://status.railway.app

---

## Quick Deploy Checklist

- [ ] Create Railway account
- [ ] Connect GitHub repository
- [ ] Add Redis service
- [ ] Deploy API service
- [ ] Deploy Worker service
- [ ] Configure environment variables
- [ ] Add persistent volume
- [ ] Test health endpoint
- [ ] Test authentication
- [ ] Test job queue
- [ ] Monitor logs
- [ ] Set up custom domain (optional)

Good luck with your deployment! 🚀
