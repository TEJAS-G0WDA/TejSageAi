# TejSage AI - API Documentation

## FastAPI Backend Server

The backend runs on **port 8000** and provides RESTful API endpoints for all chatbot operations.

---

## 🌐 Base URL

- **Local Development:** `http://localhost:8000`
- **Docker:** `http://backend:8000` (from frontend container)

---

## 📡 API Endpoints

### 1. Health Check

**GET** `/`

Root endpoint - API health check

**Response:**
```json
{
  "service": "TejSage AI API",
  "status": "running",
  "version": "1.0.0"
}
```

---

**GET** `/health`

Health check endpoint

**Response:**
```json
{
  "status": "healthy",
  "service": "TejSage AI"
}
```

---

### 2. Upload Dataset

**POST** `/upload`

Upload a CSV or JSON dataset

**Request:**
- Content-Type: `multipart/form-data`
- Body: File upload field named `file`

**Example (curl):**
```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@data/sample_sales.csv"
```

**Response (Success):**
```json
{
  "success": true,
  "message": "Successfully uploaded sample_sales.csv! Created 45 knowledge chunks."
}
```

**Response (Error):**
```json
{
  "detail": "Unsupported file type. Please upload CSV or JSON."
}
```

---

### 3. Query Data

**POST** `/query`

Ask a question about the uploaded data

**Request Body:**
```json
{
  "question": "What is the total revenue?"
}
```

**Example (curl):**
```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the total revenue?"}'
```

**Response:**
```json
{
  "answer": "Based on the uploaded data, the total revenue is $15,234.50 across 30 orders."
}
```

---

### 4. Get Datasets

**GET** `/datasets`

Get list of all uploaded datasets

**Response:**
```json
[
  {
    "id": 1,
    "filename": "sample_sales.csv",
    "upload_date": "2026-02-24T15:30:00",
    "file_type": "csv",
    "row_count": 30
  },
  {
    "id": 2,
    "filename": "products.json",
    "upload_date": "2026-02-24T16:00:00",
    "file_type": "json",
    "row_count": 150
  }
]
```

---

### 5. System Status

**GET** `/status`

Get system status (Ollama connection, database, etc.)

**Response:**
```json
{
  "ollama_status": "Ollama is connected!",
  "ollama_connected": true,
  "total_datasets": 2,
  "database_ready": true
}
```

---

### 6. Reset Data

**DELETE** `/reset`

Clear all data and reset the system

**Response:**
```json
{
  "success": true,
  "message": "All data has been cleared!"
}
```

---

## 🔧 Interactive API Documentation

FastAPI automatically generates interactive API documentation:

### Swagger UI (Recommended)
**URL:** `http://localhost:8000/docs`

Features:
- Try out all endpoints
- See request/response schemas
- Test with sample data

### ReDoc
**URL:** `http://localhost:8000/redoc`

Features:
- Clean documentation view
- Downloadable OpenAPI spec

---

## 📝 Request/Response Models

### QueryRequest
```python
{
  "question": str  # Required
}
```

### QueryResponse
```python
{
  "answer": str
}
```

### StatusResponse
```python
{
  "ollama_status": str,
  "ollama_connected": bool,
  "total_datasets": int,
  "database_ready": bool
}
```

### DatasetInfo
```python
{
  "id": int,
  "filename": str,
  "upload_date": str,
  "file_type": str,
  "row_count": int
}
```

### MessageResponse
```python
{
  "success": bool,
  "message": str
}
```

---

## 🚀 Running the API Server

### Local Development

```bash
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Navigate to backend
cd backend

# Run with uvicorn
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

### Docker

```bash
# Build and run with Docker Compose
docker-compose up --build

# Backend will be available at http://localhost:8000
```

---

## 🔐 CORS Configuration

CORS is currently set to allow all origins (`*`) for development. In production, update `api.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],  # Specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 📊 Testing the API

### Using Python requests

```python
import requests

# Upload file
files = {"file": open("data/sample_sales.csv", "rb")}
response = requests.post("http://localhost:8000/upload", files=files)
print(response.json())

# Query data
query = {"question": "What is the average price?"}
response = requests.post("http://localhost:8000/query", json=query)
print(response.json())
```

### Using curl

```bash
# Upload dataset
curl -X POST http://localhost:8000/upload \
  -F "file=@data/sample_sales.csv"

# Query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Show me top products"}'

# Get datasets
curl http://localhost:8000/datasets

# Check status
curl http://localhost:8000/status
```

---

## 🐛 Error Handling

All endpoints return appropriate HTTP status codes:

- `200` - Success
- `400` - Bad Request (invalid input)
- `500` - Internal Server Error

Error responses include a `detail` field:

```json
{
  "detail": "Error description here"
}
```

---

## 📈 Performance Considerations

- File uploads are limited by server memory
- Large datasets (>10MB) may take longer to process
- Vector database creation scales with data size
- LLM queries typically take 2-10 seconds depending on hardware

---

**For more information, visit the auto-generated docs at `http://localhost:8000/docs`**
