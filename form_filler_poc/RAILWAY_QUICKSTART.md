# Railway Quick Start Guide

Get your form_filler_poc deployed to Railway in 5 minutes! 🚀

## Prerequisites

- GitHub account with your code pushed
- Railway account ([railway.app](https://railway.app))
- API keys ready (Gemini/OpenAI)

---

## Step-by-Step Deployment

### 1. Create Railway Project (2 min)

1. Go to [railway.app](https://railway.app/dashboard)
2. Click **"New Project"**
3. Select **"Deploy from GitHub repo"**
4. Choose your repository
5. Railway will start building automatically

### 2. Add Redis Service (1 min)

1. In your project, click **"+ New"**
2. Select **"Database"** → **"Add Redis"**
3. Done! Railway creates Redis automatically

### 3. Configure API Service (1 min)

1. Click on your service (the one that just deployed)
2. Go to **"Variables"** tab
3. Add these environment variables:

```bash
# Required
GEMINI_API_KEY=your_gemini_api_key_here
REDIS_URL=${{Redis.REDIS_URL}}
BROWSER_HEADLESS=true
PYTHONUNBUFFERED=1

# Optional (if using ChromaDB Cloud)
CHROMA_API_KEY=your_key
CHROMA_TENANT=your_tenant
CHROMA_DATABASE=your_database
```

4. Go to **"Settings"** tab
5. Set **Start Command**: `uvicorn form_filler_poc.api:app --host 0.0.0.0 --port $PORT`
6. Set **Health Check Path**: `/health`

### 4. Add Worker Service (1 min)

1. Click **"+ New"** → **"GitHub Repo"**
2. Select the same repository
3. Set **Root Directory**: `form_filler_poc`
4. Go to **"Variables"** and add the same variables as API (except PORT)
5. Set **Start Command**: `python -m form_filler_poc.scripts.cli run --continuous`

### 5. Add Persistent Volume (30 sec)

1. In API service → **"Settings"** → **"Volumes"**
2. Click **"Add Volume"**
3. Mount path: `/app/data`
4. Repeat for Worker service (optional, or use separate volume)

### 6. Test It! (30 sec)

1. Get your API URL from Railway dashboard
2. Test health endpoint:
   ```bash
   curl https://your-app.railway.app/health
   ```
3. Should return: `{"status": "healthy", ...}`

---

## Environment Variables Reference

### Required for Both Services:

| Variable | Description | Example |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Your Gemini API key | `AIza...` |
| `REDIS_URL` | Redis connection (auto-set) | `${{Redis.REDIS_URL}}` |
| `BROWSER_HEADLESS` | Run browser headless | `true` |
| `PYTHONUNBUFFERED` | Python logging | `1` |

### Optional:

| Variable | Description | When Needed |
|----------|-------------|-------------|
| `CHROMA_API_KEY` | ChromaDB Cloud key | Using ChromaDB Cloud |
| `CHROMA_TENANT` | ChromaDB tenant | Using ChromaDB Cloud |
| `CHROMA_DATABASE` | ChromaDB database | Using ChromaDB Cloud |
| `OPENAI_API_KEY` | OpenAI key | Using OpenAI instead |
| `ANTHROPIC_API_KEY` | Anthropic key | Using Claude instead |

---

## Common Issues & Fixes

### ❌ Build Fails

**Fix**: Check Dockerfile is in `form_filler_poc/` directory

### ❌ Can't Connect to Redis

**Fix**: 
1. Verify Redis service is running
2. Check `REDIS_URL=${{Redis.REDIS_URL}}` is set
3. Restart API service

### ❌ Worker Not Processing Jobs

**Fix**:
1. Check worker logs in Railway dashboard
2. Verify `REDIS_URL` is set in worker service
3. Ensure worker start command is correct

### ❌ Port Already in Use

**Fix**: Railway sets `PORT` automatically - don't hardcode port 8001

---

## What Gets Deployed

```
Railway Project
├── Redis Service (Database)
│   └── Automatic Redis instance
│
├── API Service (Main API)
│   ├── FastAPI server
│   ├── Port: $PORT (Railway sets this)
│   └── Volume: /app/data (persistent)
│
└── Worker Service (Background Jobs)
    ├── Job processor
    ├── Browser automation
    └── Volume: /app/data (optional)
```

---

## Next Steps

1. ✅ Test `/health` endpoint
2. ✅ Test `/auth/signup` endpoint
3. ✅ Check worker logs for "Worker started"
4. ✅ Test job queue with `/api/users/apply-queue`
5. ✅ Set up custom domain (optional)

---

## Cost

**Hobby Plan**: $5/month
- Includes $5 credit
- Perfect for testing
- Pay-as-you-go after credit

**Estimated Usage**: $3-8/month for testing phase

---

## Need Help?

- Full Guide: See `RAILWAY_DEPLOYMENT.md`
- Railway Docs: https://docs.railway.app
- Railway Discord: https://discord.gg/railway

---

## Quick Checklist

- [ ] Railway account created
- [ ] Project created from GitHub
- [ ] Redis service added
- [ ] API service configured
- [ ] Worker service configured
- [ ] Environment variables set
- [ ] Volume added for persistence
- [ ] Health endpoint tested
- [ ] Worker logs checked

**You're all set! 🎉**
