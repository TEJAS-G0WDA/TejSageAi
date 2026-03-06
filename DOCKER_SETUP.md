# Docker Setup Guide

This guide explains how to run TejSage AI using Docker containers.

## Prerequisites

- Docker Desktop installed and running
- Ollama running on your host machine (for LLM inference)

## Quick Start

### 1. Build and Start Containers

```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode (background)
docker-compose up --build -d
```

### 2. Access the Application

- **Frontend (Streamlit)**: http://localhost:8501
- **Backend (FastAPI)**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

### 3. Stop Containers

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (clears data)
docker-compose down -v
```

## Architecture

### Services

1. **Backend Container** (`tejsage-backend`)
   - FastAPI application
   - Port: 8000
   - Handles file uploads, queries, and LLM interactions
   - Connects to Ollama on host machine

2. **Frontend Container** (`tejsage-frontend`)
   - Streamlit application
   - Port: 8501
   - User interface
   - Connects to backend container

### Volumes

- `./data`: Shared data directory
- `./uploads`: File uploads storage
- `./backend/chroma_db`: Vector database persistence

### Network

Both containers run on a bridge network (`tejsage-network`) for inter-container communication.

## Development vs Production

### Development Mode (Current)

```yaml
# docker-compose.yml uses volume mounting for live code updates
volumes:
  - ./backend:/app
  - ./frontend:/app
```

This allows you to edit code on your host and see changes automatically.

### Production Mode

For production, you should:

1. Remove volume mounts for code directories
2. Remove `--reload` from uvicorn command
3. Use production WSGI server
4. Set proper environment variables

## Troubleshooting

### Backend Health Check Fails

If the backend health check fails:
```bash
# Check backend logs
docker logs tejsage-backend

# Verify Ollama is running on host
curl http://localhost:11434/api/tags
```

### Frontend Can't Connect to Backend

```bash
# Check if backend is running
docker ps

# Check network connectivity
docker exec tejsage-frontend ping backend
```

### Database Persistence Issues

```bash
# Verify volume mounts
docker inspect tejsage-backend | grep Mounts -A 20

# Check permissions
ls -la ./backend/chroma_db
```

## Useful Commands

```bash
# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Restart a service
docker-compose restart backend

# Rebuild without cache
docker-compose build --no-cache

# Execute command in container
docker exec -it tejsage-backend bash

# Check container status
docker-compose ps
```

## Environment Variables

### Backend
- `PYTHONUNBUFFERED=1`: Enable Python output buffering
- Ollama accessed via `host.docker.internal`

### Frontend
- `BACKEND_URL=http://backend:8000`: Backend API URL
- `PYTHONUNBUFFERED=1`: Enable Python output buffering

## Notes

- Ollama runs on the host machine, not in a container
- Both containers use `host.docker.internal` to access host services
- Data persists across container restarts via volume mounts
- Health checks ensure backend is ready before frontend starts
