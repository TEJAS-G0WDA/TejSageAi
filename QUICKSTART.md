# 🚀 TejSage AI - Quick Start Guide

## ✅ Project Setup Complete!

Your TejSage AI chatbot project has been created successfully!

## 📁 Project Structure Created

```
PromptIQ Task/
├── backend/
│   ├── app.py              # Main backend logic
│   ├── api.py              # FastAPI server ⭐ NEW!
│   ├── database.py         # SQLite database handler
│   ├── llm_handler.py      # Ollama + LangChain RAG
│   ├── requirements.txt    # Backend dependencies
│   └── Dockerfile          # Backend container
│
├── frontend/
│   ├── streamlit_app.py    # Streamlit UI (main app)
│   ├── requirements.txt    # Frontend dependencies
│   └── Dockerfile          # Frontend container
│
├── data/
│   └── sample_sales.csv    # Sample dataset for testing
│
├── uploads/                # Uploaded files storage
├── venv/                   # Virtual environment
├── docker-compose.yml      # Docker orchestration
├── .gitignore             # Git ignore rules
└── README.md              # Full documentation
```

---

## 🎯 Next Steps - What You Need to Do

### Step 1: Install Required Software (Must Have!)

1. **Install Ollama** 
   - Download from: https://ollama.ai/download
   - Install for Windows
   - Open PowerShell and run:
     ```bash
     ollama pull llama3.2:1b
     ```
   - Keep Ollama running in background

2. **Install Docker Desktop** (for containerization)
   - Download from: https://www.docker.com/products/docker-desktop
   - Install and start Docker Desktop

---

### Step 2: Install Python Dependencies

**Install Backend & Frontend Dependencies:**

Open PowerShell in this folder and run:

```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Install backend dependencies (includes FastAPI)
cd backend
pip install -r requirements.txt

# Install frontend dependencies
cd ../frontend
pip install -r requirements.txt

# Go back to root
cd ..
```

**Quick Install (Alternative):**

```powershell
.\venv\Scripts\Activate.ps1
pip install streamlit pandas requests langchain langchain-community ollama chromadb fastapi uvicorn python-multipart
```

---

### Step 3: Test the Application Locally

**You need TWO terminal windows:**

**Terminal 1 - Start Ollama:**
```powershell
# Make sure Ollama is running
ollama serve
```

**Terminal 2 - Start Backend API:**
```powershell
# Activate venv
.\venv\Scripts\Activate.ps1

# Run FastAPI backend
cd backend
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 3 - Start Frontend:**
```powershell
# Activate venv in another terminal
.\venv\Scripts\Activate.ps1

# Run Streamlit app
cd frontend
streamlit run streamlit_app.py
```

The app will open automatically at: **http://localhost:8501**

The backend API docs are at: **http://localhost:8000/docs** (FastAPI auto-generated)

---

### Step 4: Run with Docker (After Testing)

```powershell
# Build and start containers
docker-compose up --build

# Access app at: http://localhost:8501

# Stop containers: Ctrl+C, then
docker-compose down
```

---

## 📊 How to Use TejSage AI

1. **Upload Dataset**
   - Click "Browse files" in sidebar
   - Upload the provided `sample_sales.csv` or your own CSV/JSON file

2. **Ask Questions**
   - "What is the total revenue?"
   - "Show me top 5 products"
   - "How many orders are there?"
   - "What is the average price?"

3. **Chat Interface**
   - Type questions in the chat input
   - Get AI-powered responses based on your data

---

## 🔧 Troubleshooting

### Issue: "Ollama connection failed"
**Solution:**
```bash
# Start Ollama server
ollama serve

# In another terminal, test connection
ollama run llama3.2:1b "hello"
```

### Issue: "Module not found"
**Solution:**
```bash
.\venv\Scripts\Activate.ps1
pip install streamlit langchain langchain-community ollama chromadb pandas
```

### Issue: "Port 8501 already in use"
**Solution:**
```bash
# Edit frontend/streamlit_app.py or use different port
streamlit run frontend/streamlit_app.py --server.port 8502
```

### Issue: "Out of GPU memory"
**Solution:**
- Use smaller model: `ollama pull llama3.2:1b`
- Close other GPU applications
- Reduce context window in `backend/llm_handler.py`

---

## 🎨 Customization

### Change AI Model
Edit `backend/llm_handler.py`:
```python
# Line 11
self.model_name = "mistral"  # or "gemma:2b", "tinyllama"
```

### Change UI Theme
Edit `frontend/streamlit_app.py` - modify CSS in the `st.markdown()` section

---

## 📝 Testing Checklist

- [ ] Ollama installed and running
- [ ] Python dependencies installed
- [ ] Streamlit app launches successfully
- [ ] Can upload CSV file
- [ ] Can ask questions and get responses
- [ ] Docker containers build successfully
- [ ] Docker app runs on localhost:8501

---

## 🎓 What to Submit to PromptIQ

1. **GitHub Repository** with all code
2. **README.md** (already created)
3. **Screenshots** of:
   - App running
   - Dataset uploaded
   - Chat interaction
   - Docker containers running
4. **Short Demo Video** (2-3 minutes)

---

## 📞 Need Help?

Check the main **README.md** for detailed documentation.

**Good Luck with your PromptIQ Internship! 🚀**
