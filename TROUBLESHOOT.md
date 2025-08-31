# FactualLM Troubleshooting Guide

## Common Issues and Solutions

### Docker Issues

#### Services won't start
```bash
# Check if ports are already in use
netstat -an | grep -E "8000|5173|5432"

# Stop conflicting services or change ports in docker-compose.yml
```

#### Build failures
```bash
# Clean Docker cache
docker system prune -a

# Rebuild without cache
docker-compose build --no-cache
```

#### Container keeps restarting
```bash
# Check logs
docker-compose logs backend
docker-compose logs frontend

# Common fix: ensure database is ready
docker-compose up db -d
sleep 10
docker-compose up backend frontend
```

### Database Issues

#### Migration failures
```bash
# Reset database
docker-compose down -v
docker-compose up db -d
sleep 5
docker-compose exec backend alembic upgrade head
```

#### Connection refused
```bash
# Verify PostgreSQL is running
docker-compose ps db

# Check connection string
echo $DATABASE_URL
# Should be: postgresql://factuallm:factuallm@db:5432/factuallm
```

#### Seeding fails
```bash
# Run migrations first
docker-compose exec backend alembic upgrade head

# Then seed
docker-compose exec backend python scripts/seed_demo.py
```

### Frontend Issues

#### Blank page or 404
```bash
# Check frontend logs
docker-compose logs frontend

# Verify build completed
docker-compose exec frontend ls -la /usr/share/nginx/html
```

#### API connection errors
```bash
# Check CORS settings
# Frontend Dockerfile should have VITE_API_URL set correctly

# Rebuild with correct API URL
docker-compose build --build-arg VITE_API_URL=http://localhost:8000 frontend
```

#### CSP (Content Security Policy) errors
- Check browser console for CSP violations
- Modify nginx.conf in frontend/Dockerfile if needed
- Allow 'unsafe-inline' for development only

### Backend Issues

#### Import errors
```bash
# Ensure all dependencies installed
docker-compose exec backend pip list

# Reinstall if needed
docker-compose exec backend pip install -r requirements.txt
```

#### Spacy model missing
```bash
docker-compose exec backend python -m spacy download en_core_web_sm
```

#### File upload failures
```bash
# Check uploads directory permissions
docker-compose exec backend ls -la /app/uploads

# Fix permissions
docker-compose exec backend chmod 755 /app/uploads
```

### Windows-Specific Issues

#### Line ending problems
```bash
# Configure Git
git config --global core.autocrlf false

# Convert scripts
dos2unix scripts/*.sh
```

#### Path issues in Docker
- Use forward slashes in Dockerfiles
- Use absolute paths in volume mounts
- Example: `C:/Users/name/project` not `C:\Users\name\project`

#### Bash scripts fail
```bash
# Use Git Bash or WSL
# Or convert to PowerShell:
powershell -File scripts/ci_smoke.ps1
```

### Node/NPM Issues

#### Dependencies not installed
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

#### Playwright browsers missing
```bash
cd frontend
npx playwright install chromium
```

#### Build errors
```bash
# Clear cache
cd frontend
rm -rf dist .vite
npm run build
```

### CI/CD Issues

#### GitHub Actions failing
- Check workflow logs in Actions tab
- Common issues:
  - Playwright browsers not installed
  - Services not ready (increase wait time)
  - Environment variables not set

#### E2E tests timeout
```bash
# Increase timeout in playwright.config.ts
timeout: 60000  # 60 seconds

# Or run headed mode locally
cd frontend
npx playwright test --headed
```

### Performance Issues

#### Slow queries
```bash
# Check database indexes
docker-compose exec backend alembic upgrade head

# Verify indexes created
docker-compose exec db psql -U factuallm -c "\d events"
```

#### High memory usage
```bash
# Limit Docker resources in docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
```

#### Embedding generation slow
- Consider using smaller models
- Cache embeddings in database
- Use batch processing

### Chat/Timeline Issues

#### No results returned
```bash
# Verify data exists
docker-compose exec backend python -c "
from app.db.database import SessionLocal
from app.db.models import Document, Event
db = SessionLocal()
print(f'Documents: {db.query(Document).count()}')
print(f'Events: {db.query(Event).count()}')
"
```

#### Citations not linking
- Check document IDs match between database and UI
- Verify page numbers and spans are correct
- Test with curl to isolate frontend/backend issues

#### Filters not working
- Check browser console for errors
- Verify API response format matches expected structure
- Test API directly with curl

### Debugging Tips

#### Enable debug logging
```python
# backend/app/core/config.py
LOG_LEVEL = "DEBUG"
```

#### Use interactive shell
```bash
docker-compose exec backend python
>>> from app.db.database import SessionLocal
>>> from app.db.models import *
>>> db = SessionLocal()
>>> db.query(Document).all()
```

#### Monitor in real-time
```bash
# Watch all logs
docker-compose logs -f

# Watch specific service
docker-compose logs -f backend --tail=50
```

#### Test endpoints
```bash
# Health check
curl http://localhost:8000/health

# Timeline
curl http://localhost:8000/api/v1/timeline?page=1&limit=1

# Documents
curl http://localhost:8000/api/v1/documents
```

## Getting Help

1. Check logs first: `docker-compose logs`
2. Search existing issues: https://github.com/factuallm/factuallm/issues
3. Include in bug reports:
   - OS and Docker version
   - Full error messages
   - Steps to reproduce
   - Relevant config files

## Quick Fixes Checklist

- [ ] Ports available (8000, 5173, 5432)
- [ ] Docker daemon running
- [ ] Database migrations run
- [ ] Frontend built successfully
- [ ] Environment variables set
- [ ] File permissions correct
- [ ] Dependencies installed
- [ ] Services healthy (check with ci_smoke.sh)

## Reset Everything

If all else fails, complete reset:

```bash
# Stop everything
docker-compose down -v

# Clean Docker
docker system prune -a --volumes

# Remove local files
rm -rf uploads/
rm -rf backend/__pycache__
rm -rf frontend/node_modules
rm -rf frontend/dist

# Start fresh
make demo
```