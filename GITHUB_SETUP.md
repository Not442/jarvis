# GitHub Setup Instructions for Jarvis

Follow these steps to create a GitHub repository and enable CI/CD:

## 1. Create GitHub Repository

**Option A: Via GitHub Web UI**
1. Go to https://github.com/new
2. Create repository named `jarvis`
3. Description: "Computer control agent with NLP intent processing"
4. Make it **Public** (for Docker Hub integration)
5. Do NOT initialize with README (we have one)
6. Click "Create repository"

**Option B: Via GitHub CLI**
```bash
gh repo create jarvis --public --source=. --remote=origin --push
```

## 2. Add GitHub Secrets for CI/CD

Navigate to: **GitHub Repo → Settings → Secrets and variables → Actions**

Add these secrets:
- **DOCKER_USERNAME**: Your Docker Hub username (e.g., `prosskay`)
- **DOCKER_TOKEN**: Your Docker Hub access token (see below)

### Get Docker Hub Access Token:
1. Go to https://hub.docker.com/settings/security
2. Click "New Access Token"
3. Name it: `jarvis-ci`
4. Copy the token (you won't see it again)
5. Paste into GitHub secret `DOCKER_TOKEN`

## 3. Push Code to GitHub

```bash
# Initialize git (if not already done)
git init
git add .
git commit -m "Initial commit: Jarvis v2.1.0 with 42 intents"

# Add GitHub remote
git remote add origin https://github.com/YOUR_USERNAME/jarvis.git
git branch -M main

# Push to GitHub
git push -u origin main
```

## 4. Verify CI/CD

1. Go to your GitHub repo
2. Click **Actions** tab
3. You should see "Build and Push to Docker Hub" workflow running
4. Wait for it to complete (usually 5-10 minutes)
5. Check Docker Hub — new image should appear at `prosskay/jarvis:latest`

## 5. Automate Future Builds

### On every push to main:
```bash
git add .
git commit -m "feat: add new intents"
git push origin main
# GitHub Actions automatically builds and pushes to Docker Hub
```

### Create tagged releases:
```bash
git tag v2.2.0
git push origin v2.2.0
# GitHub Actions builds and tags: prosskay/jarvis:2.2.0
```

### Push to specific branch (won't auto-push):
```bash
git checkout -b feature/new-feature
git push origin feature/new-feature
# Creates PR, CI runs tests, but no Docker Hub push
```

## 6. Set Up Branch Protection (Optional)

Go to **Settings → Branches → Add rule**:
- Branch name pattern: `main`
- Require pull request reviews before merging: ✓
- Require status checks to pass: ✓
- Require CI to pass before merge: ✓

## 7. Link Docker Hub & GitHub (Optional)

For automated builds from Docker Hub directly:
1. Go to https://hub.docker.com/settings/linked-accounts
2. Connect GitHub account
3. Go to Docker Hub repository `prosskay/jarvis`
4. Click "Builds" → "Link to Repository"
5. Select `your-username/jarvis` repo

This creates redundant builds (GitHub Actions already does this).

## 8. Commands Reference

```bash
# Clone repo (for new machines)
git clone https://github.com/YOUR_USERNAME/jarvis.git
cd jarvis

# Check status
git status

# See workflow runs
gh run list

# View workflow logs
gh run view <run-id> --log

# Cancel a workflow
gh run cancel <run-id>
```

## Workflow Triggers

The `.github/workflows/docker-build.yml` is triggered by:

| Event | Action |
|-------|--------|
| Push to `main` | Build + push to Docker Hub as `latest` |
| Push to `develop` | Build + push to Docker Hub as `develop` |
| Create tag `v*` | Build + push to Docker Hub with version tag |
| Pull Request to `main` | Build + test (no push) |

## Troubleshooting CI/CD

### Workflow not running
- Check repo has `.github/workflows/docker-build.yml`
- Verify secrets are set (DOCKER_USERNAME, DOCKER_TOKEN)
- Check branch is `main` or has a tag

### Push fails
- Verify Docker credentials in GitHub secrets
- Check Docker Hub rate limits (50 pulls/6hrs free tier)
- Regenerate Docker Hub token if expired

### Need to re-run workflow
```bash
gh run rerun <run-id>
```

### View failed job logs
```bash
gh run view <run-id> --log
```

## Next Steps

1. ✅ Push code to GitHub
2. ✅ Wait for GitHub Actions to build
3. ✅ Verify image on Docker Hub
4. ✅ Create a PR to test the workflow
5. ✅ Add teammates to GitHub repo
6. ✅ Enable branch protection
7. ✅ Set up Slack/Email notifications (optional)
