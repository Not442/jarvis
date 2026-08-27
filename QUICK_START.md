# Quick Start - GitHub & CI/CD Setup

Your Jarvis project is ready. Here's what to do next:

## Step 1: Create GitHub Repository

### Via GitHub Web UI (Easiest):
1. Go to https://github.com/new
2. Name: `jarvis`
3. Description: `Computer control agent with NLP intent processing`
4. **Public** repository
5. **Do NOT** initialize with README
6. Click "Create repository"

### Via GitHub CLI:
```bash
cd C:\Users\mphot\projects\jarvis
gh repo create jarvis --public --source=. --remote=origin --push
```

## Step 2: Get Docker Hub Token

1. Go to https://hub.docker.com/settings/security
2. Click "New Access Token"
3. Name: `jarvis-ci`
4. Copy the token

## Step 3: Add GitHub Secrets

1. Go to your GitHub repo: `https://github.com/YOUR_USERNAME/jarvis`
2. Click **Settings**
3. Click **Secrets and variables → Actions**
4. Click **New repository secret**
5. Add:
   - **Name**: `DOCKER_USERNAME` | **Value**: `prosskay`
   - **Name**: `DOCKER_TOKEN` | **Value**: (paste token from Step 2)

## Step 4: Push to GitHub

```bash
cd C:\Users\mphot\projects\jarvis
git remote add origin https://github.com/YOUR_USERNAME/jarvis.git
git branch -M main
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual GitHub username.

## Step 5: Verify CI/CD

1. Go to your repo on GitHub
2. Click **Actions** tab
3. Watch the "Build and Push to Docker Hub" workflow run
4. Wait 5-10 minutes for completion
5. Check Docker Hub — image should be at: `prosskay/jarvis:main` or `prosskay/jarvis:latest`

## Step 6: Future Deployments

### Make code changes and push:
```bash
cd C:\Users\mphot\projects\jarvis
# Edit files...
git add .
git commit -m "feat: add new intents"
git push
# CI/CD runs automatically!
```

### Create a release:
```bash
git tag v2.2.0
git push origin v2.2.0
# Creates: prosskay/jarvis:2.2.0 automatically
```

## Testing Locally

```bash
cd C:\Users\mphot\projects\jarvis
docker compose up --build
```

Then test:
```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/nlp/intent \
  -H "X-API-Key: test-key-123" \
  -d "{\"intent\": \"list_files\"}" \
  -H "Content-Type: application/json"
```

## Files Included

- ✅ `.github/workflows/docker-build.yml` — CI/CD pipeline
- ✅ `.gitignore` — Ignores secrets, cache, venv
- ✅ `README.md` — User documentation
- ✅ `DEVELOPMENT.md` — Dev setup & contributing
- ✅ `DEPLOYMENT.md` — AWS, Azure, Kubernetes guides
- ✅ `GITHUB_SETUP.md` — Detailed GitHub setup
- ✅ `.env.example` — Environment template
- ✅ `app.py` — Jarvis with 42 intents
- ✅ `requirements.txt` — Python deps
- ✅ `Dockerfile` — Multi-stage build
- ✅ `docker-compose.yml` — Local orchestration

## Troubleshooting

### CI/CD not running
- Verify repo is public
- Check secrets are added (DOCKER_USERNAME, DOCKER_TOKEN)
- Ensure `.github/workflows/docker-build.yml` exists

### Push fails
- Verify username/token in GitHub secrets
- Check Docker Hub account limits
- Regenerate Docker Hub token if expired

### Need help?
- Read `GITHUB_SETUP.md` for detailed steps
- Check `.github/workflows/docker-build.yml` for workflow definition
- Run `docker compose logs` locally to debug

## Commands Reference

```bash
# Clone repo on new machine
git clone https://github.com/YOUR_USERNAME/jarvis.git
cd jarvis

# Check git status
git status

# View workflow runs
gh run list

# View workflow logs
gh run view <run-id> --log

# Push changes
git add .
git commit -m "your message"
git push

# Create release
git tag v2.2.0
git push origin v2.2.0
```

**Ready? Go create that repo at https://github.com/new** 🚀
