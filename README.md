# 🤖 TejSage AI - Local AI Chatbot for Dataset Q&A

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.32-red.svg)](https://streamlit.io/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)
[![LangChain](https://img.shields.io/badge/LangChain-Powered-green.svg)](https://langchain.com/)

**TejSage AI** is an intelligent chatbot that allows users to upload datasets (CSV/JSON) and ask questions about the data using natural language. Built entirely for local deployment with no cloud dependencies.

> **Built by:** Tejas Gowda  
> **For:** PromptIQ Internship Challenge  
> **Hardware:** RTX 3050 (4GB), Intel i5, 16GB RAM

---

## 🌟 Features

- ✅ **Upload CSV/JSON datasets** via intuitive UI
- ✅ **Store data in SQLite** database for persistence
- ✅ **RAG (Retrieval Augmented Generation)** using LangChain + ChromaDB
- ✅ **Local LLM** via Ollama (Llama 3.2)
- ✅ **Beautiful Streamlit frontend** with chat interface
- ✅ **Fully Dockerized** - Backend & Frontend containers
- ✅ **100% Local** - No cloud APIs, no internet required
- ✅ **Optimized for 4GB VRAM** GPUs

---

## 🏗️ Architecture

```
┌─────────────────────────────────┐
│   Streamlit UI (Port 8501)      │  Frontend
│   - File Upload                 │
│   - Chat Interface              │
│   - Dataset Management          │
└────────────┬────────────────────┘
             │ HTTP/REST API
             ▼
┌─────────────────────────────────┐
│   FastAPI Server (Port 8000)    │  Backend
│   - RESTful Endpoints           │
│   - Request Validation          │
│   - Business Logic              │
└────────────┬────────────────────┘
             │
         ┌───┴───┬─────────────┬──────────┐
         ▼       ▼             ▼          ▼
    ┌────────┐ ┌──────┐  ┌─────────┐  ┌──────────┐
    │ SQLite │ │ LLM  │  │ChromaDB │  │  Ollama  │
    │   DB   │ │Logic │  │(Vector) │  │  Server  │
    └────────┘ └──────┘  └─────────┘  └──────────┘
                                       (Host Machine)
```

**Key Components:**
- **Frontend (Streamlit)**: User interface on port 8501
- **Backend (FastAPI)**: REST API server on port 8000
- **Database (SQLite)**: Stores uploaded datasets
- **Vector DB (ChromaDB)**: Stores embeddings for RAG
- **LLM (Ollama)**: Local AI model (Llama 3.2)

**Communication Flow:**
1. User uploads file via Streamlit UI
2. Frontend sends HTTP POST to `/upload` endpoint
3. Backend processes file, stores in SQLite
4. Creates embeddings and stores in ChromaDB
5. User asks question via chat
6. Frontend posts query to `/query` endpoint
7. Backend retrieves relevant context from vector DB
8. Sends context + question to Ollama LLM
9. Returns answer to frontend
10. Frontend displays response to user

---

## 📋 Prerequisites

### Required Software
- **Python 3.10+** ([Download](https://www.python.org/downloads/))
- **Docker Desktop** ([Download](https://www.docker.com/products/docker-desktop))
- **Ollama** ([Download](https://ollama.ai/download))

### Hardware Requirements
- **Minimum:** 8GB RAM, 4GB GPU VRAM
- **Recommended:** 16GB RAM, 6GB+ GPU VRAM

---

## 🚀 Quick Start

### Option 1: Run with Docker (Recommended)

1. **Install Ollama and download the model:**
   ```bash
   # Install Ollama from https://ollama.ai/download
   
   # Pull the lightweight model
   ollama pull llama3.2:1b
   
   # Keep Ollama running
   ollama serve
   ```

2. **Build and run Docker containers:**
   ```bash
   # Clone or navigate to project directory
   cd "C:\Users\TEJAS GOWDA\Desktop\PromptIQ Task"
   
   # Build and start containers
   docker-compose up --build
   ```

3. **Access the application:**
   - Open browser: **http://localhost:8501**

4. **Stop containers:**
   ```bash
   docker-compose down
   ```

---

### Step 2: Run Locally (Without Docker)

1. **Setup Ollama:**
   ```bash
   ollama pull llama3.2:1b
   ollama serve
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   ```

3. **Install dependencies:**
   ```bash
   # Backend dependencies (includes FastAPI)
   cd backend
   pip install -r requirements.txt
   
   # Frontend dependencies
   cd ../frontend
   pip install -r requirements.txt
   cd ..
   ```

4. **Run the backend API server:**
   ```bash
   # In terminal 1 (from backend folder)
   cd backend
   uvicorn api:app --reload --host 0.0.0.0 --port 8000
   ```

5. **Run the frontend:**
   ```bash
   # In terminal 2 (from frontend folder)
   cd frontend
   streamlit run streamlit_app.py
   ```

6. **Access the application:**
   - **Frontend UI:** http://localhost:8501
   - **Backend API:** http://localhost:8000
   - **API Docs:** http://localhost:8000/docs

---

## 📊 Sample Dataset

A sample sales dataset is included at `data/sample_sales.csv`. Use this to test the chatbot:

**Sample Questions:**
- "What is the total revenue?"
- "Show me the top 5 products by sales"
- "What is the average order value?"
- "How many unique customers are there?"

---

## 🎯 Usage Guide

### 1. Upload Dataset
- Click **"Browse files"** in the sidebar
- Select a CSV or JSON file
- Wait for processing confirmation

### 2. Ask Questions
- Type your question in the chat input
- Press **Send** or hit Enter
- TejSage AI will analyze the data and respond

### 3. Manage Data
- View all uploaded datasets in the sidebar
- Check system status (Ollama connection)
- Clear all data with the reset button

---

## 🔧 Configuration

### Change LLM Model

Edit `backend/llm_handler.py`:
```python
# For more powerful GPU
self.llm = Ollama(model="mistral:7b")

# For even lower VRAM (1-2GB)
self.llm = Ollama(model="tinyllama")
```

### Adjust Context Window

For better performance on lower VRAM:
```python
self.llm = Ollama(
    model="llama3.2:1b",
    num_ctx=1024  # Reduce from 2048
)
```

---

## 📁 Project Structure

```
PromptIQ Task/
├── backend/
│   ├── app.py              # Main backend logic
│   ├── api.py              # FastAPI REST API server ⭐
│   ├── database.py         # SQLite database handler
│   ├── llm_handler.py      # Ollama + LangChain integration
│   ├── requirements.txt    # Backend dependencies
│   └── Dockerfile          # Backend container config
├── frontend/
│   ├── streamlit_app.py    # Streamlit UI
│   ├── requirements.txt    # Frontend dependencies
│   └── Dockerfile          # Frontend container config
├── data/
│   ├── sample_sales.csv    # Sample dataset
│   └── tejsage.db          # SQLite database (auto-created)
├── uploads/                # Uploaded files storage
├── docker-compose.yml      # Docker orchestration
├── .gitignore
├── API_DOCS.md            # FastAPI endpoint documentation ⭐
├── QUICKSTART.md          # Quick start guide
└── README.md
```

---

## 🐛 Troubleshooting

### Ollama Connection Error
```bash
# Make sure Ollama is running
ollama serve

# Test connection
ollama run llama3.2:1b "Hello"
```

### Docker Issues
```bash
# Rebuild containers
docker-compose down
docker-compose up --build

# Check logs
docker-compose logs -f
```

### Port Already in Use
```bash
# Change port in docker-compose.yml
ports:
  - "8502:8501"  # Use different port
```

### Out of Memory (VRAM)
- Use smaller model: `ollama pull llama3.2:1b`
- Reduce context window in `llm_handler.py`
- Close other GPU applications

---

## 🧪 Testing

### Test Backend
```bash
cd backend
python app.py
```

### Test Ollama Connection
```bash
ollama list
ollama run llama3.2:1b
```

---

## 📦 Dependencies

### Backend
- `fastapi` - Modern web framework for building APIs
- `uvicorn` - ASGI server for FastAPI
- `python-multipart` - File upload support
- `langchain` - LLM framework
- `ollama` - Local LLM interface
- `chromadb` - Vector database
- `pandas` - Data manipulation
- `sqlalchemy` - Database ORM

### Frontend
- `streamlit` - Web UI framework
- `requests` - HTTP client for API calls
- `pandas` - Data display

---

## 🎓 Technical Highlights

### FastAPI Backend
- **RESTful API** design with proper endpoints
- **Pydantic models** for request/response validation
- **Auto-generated API docs** (Swagger UI + ReDoc)
- **CORS middleware** for frontend communication
- **Error handling** with appropriate HTTP status codes
- **File upload** support with multipart/form-data

### RAG Implementation
- Uses **ChromaDB** for vector storage
- **RecursiveCharacterTextSplitter** for chunking
- **Ollama embeddings** for semantic search
- **RetrievalQA chain** for context-aware responses

### Database Design
- **SQLite** for lightweight persistence
- Stores both metadata and raw data
- Supports multiple datasets
- Easy backup and migration

### Docker Optimization
- **Multi-container setup** with docker-compose
- **Service networking** for inter-container communication
- Volume mounting for data persistence
- Health checks for backend service
- **Environment variables** for configuration
- Host network access for Ollama

---

## 🚀 Future Enhancements

- [ ] Support for Excel files (.xlsx)
- [ ] Data visualization charts
- [ ] Export chat history
- [ ] Multi-model support
- [ ] API endpoint for programmatic access
- [ ] Advanced filtering and queries

---

## 📝 Notes for Evaluators

### Why This Stack?
1. **Streamlit** - Rapid UI development, Python-native
2. **SQLite** - Zero configuration, portable
3. **Ollama** - Best local LLM solution, easy setup
4. **LangChain** - Industry standard for RAG
5. **Docker** - Easy deployment, reproducible environment

### Challenges Solved
- ✅ Running LLM on 4GB VRAM (model selection + optimization)
- ✅ Efficient data chunking for large datasets
- ✅ Docker networking with host Ollama
- ✅ Real-time chat UI with Streamlit

### Time Breakdown
- **Day 1-2:** Research + Architecture design
- **Day 3-4:** Backend development (DB + LLM)
- **Day 5:** Frontend UI implementation
- **Day 6:** Docker integration + testing
- **Day 7:** Documentation + polish

---

## 📞 Contact

**Tejas Gowda**  
Built for PromptIQ AI Internship Challenge

---

## 📄 License

This project is created for educational and demonstration purposes as part of an internship challenge.

---

**Made with ❤️ using Python, LangChain, Ollama, and Streamlit**
