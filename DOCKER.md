# Docker Setup for GCal Calendar API

This document provides comprehensive instructions for running the GCal calendar API using Docker, ensuring consistent behavior across all devices and environments.

## Quick Start

### Prerequisites

- Docker Desktop (or Docker Engine + Docker Compose)
- Git (to clone the repository)

### One-Command Setup

```bash
# Clone the repository
git clone <repository-url>
cd gcal

# Start everything with one command
make dc-up
```

The application will be available at `http://localhost:8000` with a demo user already created and sample data seeded.

## Architecture

### Development Environment

```
┌─────────────────┐    ┌─────────────────┐
│   Web Container │    │  Database       │
│   (Django)      │◄──►│  (PostgreSQL)   │
│   Port: 8000    │    │  Port: 5432     │
└─────────────────┘    └─────────────────┘
```

### Production Environment

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Nginx         │    │   Web Container │    │  Database       │
│   (Reverse      │◄──►│   (Gunicorn)    │◄──►│  (PostgreSQL)   │
│    Proxy)       │    │                 │    │                 │
│   Port: 80/443  │    │   Internal      │    │  Internal       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Development Commands

### Basic Operations

```bash
# Start all services
make dc-up

# Stop all services
make dc-down

# View logs
make dc-logs

# Rebuild images
make dc-build

# Access shell in web container
make dc-shell

# Run tests
make dc-test
```

### Database Operations

```bash
# Access PostgreSQL shell
docker-compose exec db psql -U gcal -d gcal

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Seed sample data
docker-compose exec web python manage.py seed_events --email demo@example.com
```

### User Management

```bash
# Create a new user
docker-compose exec web python manage.py create_demo_user \
  --email user@example.com \
  --password password123 \
  --timezone America/New_York

# Generate authentication token
docker-compose exec web python manage.py drf_create_token user@example.com
```

## Production Deployment

### Environment Setup

1. **Create production environment file:**
```bash
cp env.prod.example .env.prod
```

2. **Edit production settings:**
```bash
# .env.prod
POSTGRES_PASSWORD=your_secure_database_password
SECRET_KEY=your_very_secure_secret_key
ALLOWED_HOSTS=your-domain.com,www.your-domain.com
CSRF_TRUSTED_ORIGINS=https://your-domain.com,https://www.your-domain.com
```

3. **Start production services:**
```bash
make dc-prod-up
```

### SSL Configuration

1. **Obtain SSL certificates** and place them in `nginx/ssl/`:
   - `cert.pem` - SSL certificate
   - `key.pem` - Private key

2. **Update nginx configuration** in `nginx/nginx.conf`:
   - Uncomment the HTTPS server block
   - Update `server_name` with your domain
   - Adjust SSL settings as needed

3. **Restart services:**
```bash
make dc-prod-down
make dc-prod-up
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgres://gcal:gcal@db:5432/gcal` |
| `SECRET_KEY` | Django secret key | `dev-secret-key-change-in-production` |
| `ALLOWED_HOSTS` | Comma-separated list of allowed hosts | `localhost,127.0.0.1,0.0.0.0` |
| `DEBUG` | Enable debug mode | `true` (dev), `false` (prod) |
| `DJANGO_LOG_LEVEL` | Logging level | `INFO` |

### Port Configuration

| Service | Development | Production |
|---------|-------------|------------|
| Web API | 8000 | 80/443 (via Nginx) |
| Database | 5432 | Internal only |
| Nginx | - | 80/443 |

### Volume Mounts

| Volume | Purpose | Location |
|--------|---------|----------|
| `postgres_data` | Database persistence | `/var/lib/postgresql/data` |
| `static_volume` | Static files | `/app/static` |
| `media_volume` | User uploads | `/app/media` |

## Troubleshooting

### Common Issues

#### 1. Port Already in Use

**Error:** `bind: address already in use`

**Solution:**
```bash
# Check what's using the port
lsof -i :8000
lsof -i :5432

# Stop conflicting services or change ports in docker-compose.yml
```

#### 2. Permission Denied

**Error:** `Permission denied` when accessing files

**Solution:**
```bash
# Fix ownership
sudo chown -R $USER:$USER .

# Rebuild containers
make dc-down
make dc-build
make dc-up
```

#### 3. Database Connection Failed

**Error:** `connection to server at "db" failed`

**Solution:**
```bash
# Check database health
docker-compose exec db pg_isready -U gcal -d gcal

# View database logs
docker-compose logs db

# Restart database
docker-compose restart db
```

#### 4. Container Won't Start

**Error:** Container exits immediately

**Solution:**
```bash
# Check logs
make dc-logs

# Rebuild from scratch
make dc-down
docker-compose build --no-cache
make dc-up
```

#### 5. Out of Memory

**Error:** Container killed due to memory limit

**Solution:**
```bash
# Increase Docker memory limit in Docker Desktop settings
# Or add memory limits to docker-compose.yml:
# deploy:
#   resources:
#     limits:
#       memory: 1G
```

### Debugging Commands

```bash
# View container status
docker-compose ps

# View resource usage
docker stats

# Access container shell
docker-compose exec web bash

# View container logs
docker-compose logs web
docker-compose logs db

# Check container health
docker-compose exec web curl -f http://localhost:8000/healthz/

# Run Django commands
docker-compose exec web python manage.py shell
docker-compose exec web python manage.py dbshell
```

### Performance Optimization

#### Database Optimization

```bash
# Access database
docker-compose exec db psql -U gcal -d gcal

# Check database size
\dt+

# Analyze query performance
EXPLAIN ANALYZE SELECT * FROM events_event WHERE owner_id = 1;

# Create indexes (if needed)
CREATE INDEX CONCURRENTLY idx_event_owner_start ON events_event(owner_id, start_time);
```

#### Container Optimization

```bash
# Use multi-stage builds for smaller images
# Add to Dockerfile:
# FROM python:3.12-slim as builder
# # ... build dependencies
# FROM python:3.12-slim as runtime
# # ... copy only runtime files

# Use .dockerignore to exclude unnecessary files
# Use specific base image tags instead of 'latest'
# Use Alpine Linux for smaller images (if compatible)
```

## Security Considerations

### Development

- Database password is hardcoded (acceptable for development)
- Debug mode is enabled
- All hosts are allowed
- No SSL/TLS encryption

### Production

- Use strong, unique passwords
- Enable SSL/TLS with valid certificates
- Restrict `ALLOWED_HOSTS` to your domain
- Set `DEBUG=False`
- Use environment variables for secrets
- Enable security headers in Nginx
- Regular security updates

## Monitoring

### Health Checks

```bash
# Application health
curl http://localhost:8000/healthz/

# Database health
docker-compose exec db pg_isready -U gcal -d gcal

# Container health
docker-compose ps
```

### Logging

```bash
# View all logs
make dc-logs

# View specific service logs
docker-compose logs web
docker-compose logs db

# Follow logs in real-time
docker-compose logs -f web
```

### Metrics

```bash
# Container resource usage
docker stats

# Database connections
docker-compose exec db psql -U gcal -d gcal -c "SELECT count(*) FROM pg_stat_activity;"

# Application metrics (if implemented)
curl http://localhost:8000/api/metrics/
```

## Backup and Recovery

### Database Backup

```bash
# Create backup
docker-compose exec db pg_dump -U gcal gcal > backup.sql

# Restore backup
docker-compose exec -T db psql -U gcal gcal < backup.sql
```

### Volume Backup

```bash
# Backup volumes
docker run --rm -v gcal_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_backup.tar.gz -C /data .

# Restore volumes
docker run --rm -v gcal_postgres_data:/data -v $(pwd):/backup alpine tar xzf /backup/postgres_backup.tar.gz -C /data
```

## Scaling

### Horizontal Scaling

```yaml
# docker-compose.scale.yml
version: '3.8'
services:
  web:
    deploy:
      replicas: 3
    environment:
      - DATABASE_URL=postgres://gcal:gcal@db:5432/gcal
```

```bash
# Scale web service
docker-compose -f docker-compose.scale.yml up -d --scale web=3
```

### Load Balancing

Use Nginx or a load balancer to distribute traffic across multiple web containers.

## Maintenance

### Regular Tasks

```bash
# Update dependencies
docker-compose exec web pip install --upgrade -r requirements.txt

# Run migrations
docker-compose exec web python manage.py migrate

# Collect static files
docker-compose exec web python manage.py collectstatic --noinput

# Clean up unused containers
docker system prune -f

# Update base images
docker-compose pull
docker-compose up -d
```

### Updates

```bash
# Update application code
git pull origin main

# Rebuild and restart
make dc-down
make dc-build
make dc-up

# Verify everything works
make dc-test
curl http://localhost:8000/healthz/
```

This Docker setup provides a robust, scalable, and maintainable environment for the GCal calendar API across all development and production scenarios.
