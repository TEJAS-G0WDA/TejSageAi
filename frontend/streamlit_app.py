"""
TejSage AI - Streamlit Frontend
AI-powered chatbot for dataset Q&A
"""

import streamlit as st
import requests
import pandas as pd
import os
import time
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

# Backend API URL (use environment variable for Docker, localhost for local dev)
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Page configuration
st.set_page_config(
    page_title="TejSage AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 3.5rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.5rem;
        animation: fadeIn 1s;
    }
    .sub-header {
        text-align: center;
        color: #666;
        margin-bottom: 2rem;
        font-size: 1.2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 1rem;
        color: white;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 1rem;
    }
    .metric-value {
        font-size: 2.5rem;
        font-weight: bold;
        margin: 0.5rem 0;
    }
    .metric-label {
        font-size: 0.9rem;
        opacity: 0.9;
    }
    .chat-message {
        padding: 1.2rem;
        border-radius: 0.8rem;
        margin-bottom: 1rem;
        border: 1px solid #e0e0e0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        animation: slideIn 0.3s;
    }
    .user-message {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white !important;
        margin-left: 2rem;
        border: none;
    }
    .user-message strong {
        color: white !important;
    }
    .assistant-message {
        background-color: #ffffff;
        color: #1f1f1f !important;
        margin-right: 2rem;
        border: 1px solid #e0e0e0;
    }
    .assistant-message strong {
        color: #667eea !important;
    }
    .timestamp {
        font-size: 0.75rem;
        color: #888;
        opacity: 0.7;
        margin-top: 0.5rem;
    }
    .stButton>button {
        width: 100%;
    }
    .info-box {
        background: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    @keyframes slideIn {
        from { transform: translateY(10px); opacity: 0; }
        to { transform: translateY(0); opacity: 1; }
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'uploaded_files' not in st.session_state:
    st.session_state.uploaded_files = set()  # Track uploaded file names
if 'query_count' not in st.session_state:
    st.session_state.query_count = 0
if 'response_times' not in st.session_state:
    st.session_state.response_times = []
if 'start_time' not in st.session_state:
    st.session_state.start_time = datetime.now()

# API Helper Functions
def check_backend_health():
    """Check if backend is available"""
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=3)
        return response.status_code == 200
    except:
        return False
def upload_file_to_backend(file):
    """Upload file to backend API"""
    try:
        files = {"file": (file.name, file, file.type)}
        # Optimized chunking reduces upload time significantly
        response = requests.post(f"{BACKEND_URL}/upload", files=files, timeout=120)
        
        if response.status_code == 200:
            return True, response.json()["message"]
        else:
            return False, response.json().get("detail", "Upload failed")
    except requests.exceptions.Timeout:
        return False, "Upload timed out. Make sure Ollama is running with 'ollama serve'"
    except requests.exceptions.ConnectionError:
        return False, "Cannot connect to backend. Make sure the backend server is running on port 8000."
    except Exception as e:
        return False, f"Error: {str(e)}"

def query_backend(question):
    """Send query to backend API and track performance"""
    try:
        start_time = time.time()
        response = requests.post(
            f"{BACKEND_URL}/query",
            json={"question": question},
            timeout=60  # Increased to 60 seconds for LLM response
        )
        end_time = time.time()
        response_time = end_time - start_time
        
        # Track metrics
        st.session_state.response_times.append(response_time)
        st.session_state.query_count += 1
        
        if response.status_code == 200:
            return response.json()["answer"], response_time
        else:
            return f"Error: {response.json().get('detail', 'Query failed')}", response_time
    except Exception as e:
        return f"Error connecting to backend: {str(e)}", 0

def get_datasets_from_backend():
    """Get list of datasets from backend"""
    try:
        response = requests.get(f"{BACKEND_URL}/datasets", timeout=5)
        
        if response.status_code == 200:
            return response.json()
        else:
            return []
    except:
        return []

def get_system_status():
    """Get system status from backend"""
    try:
        response = requests.get(f"{BACKEND_URL}/status", timeout=5)
        
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except:
        return None

def get_available_datasets():
    """Get list of datasets with vectorstores from backend"""
    try:
        response = requests.get(f"{BACKEND_URL}/datasets/available", timeout=5)
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"success": False, "datasets": [], "current_dataset": None}
    except:
        return {"success": False, "datasets": [], "current_dataset": None}

def switch_dataset(dataset_name):
    """Switch to a different dataset"""
    try:
        response = requests.post(
            f"{BACKEND_URL}/dataset/switch",
            params={"dataset_name": dataset_name},
            timeout=10
        )
        
        if response.status_code == 200:
            return True, response.json().get("message", "Switched successfully")
        else:
            return False, response.json().get("detail", "Failed to switch dataset")
    except Exception as e:
        return False, f"Error: {str(e)}"

def get_current_dataset():
    """Get currently active dataset"""
    try:
        response = requests.get(f"{BACKEND_URL}/dataset/current", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            return data.get("current_dataset")
        else:
            return None
    except:
        return None

def reset_backend():
    """Clear all data on backend"""
    try:
        response = requests.delete(f"{BACKEND_URL}/reset", timeout=10)
        
        if response.status_code == 200:
            return True, response.json()["message"]
        else:
            return False, "Reset failed"
    except Exception as e:
        return False, f"Error: {str(e)}"

def get_upload_status():
    """Check if upload is in progress"""
    try:
        response = requests.get(f"{BACKEND_URL}/upload-status", timeout=3)
        if response.status_code == 200:
            return response.json()
        return {"in_progress": False, "current_file": None}
    except:
        return {"in_progress": False, "current_file": None}

def cancel_upload():
    """Cancel current upload"""
    try:
        response = requests.post(f"{BACKEND_URL}/cancel-upload", timeout=10)
        if response.status_code == 200:
            return True, response.json()["message"]
        else:
            return False, "Cancel failed"
    except Exception as e:
        return False, f"Error: {str(e)}"

def delete_dataset(dataset_name):
    """Delete a specific dataset"""
    try:
        response = requests.delete(f"{BACKEND_URL}/dataset/{dataset_name}", timeout=10)
        if response.status_code == 200:
            return True, response.json()["message"]
        else:
            return False, response.json().get("detail", "Delete failed")
    except Exception as e:
        return False, f"Error: {str(e)}"

# Header
st.markdown('<div class="main-header">🤖 TejSage AI</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Your Intelligent Dataset Assistant - Built by Tejas Gowda</div>', unsafe_allow_html=True)

# Dashboard Metrics
datasets = get_datasets_from_backend()
status = get_system_status()
avg_response_time = sum(st.session_state.response_times) / len(st.session_state.response_times) if st.session_state.response_times else 0
session_duration = (datetime.now() - st.session_state.start_time).total_seconds() / 60

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">📊 Total Datasets</div>
            <div class="metric-value">{len(datasets) if datasets else 0}</div>
        </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">💬 Queries Asked</div>
            <div class="metric-value">{st.session_state.query_count}</div>
        </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">⚡ Avg Response</div>
            <div class="metric-value">{avg_response_time:.1f}s</div>
        </div>
    """, unsafe_allow_html=True)

with col4:
    status_emoji = "🟢" if (status and status.get('ollama_connected')) else "🔴"
    status_text = "Online" if (status and status.get('ollama_connected')) else "Offline"
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">🤖 AI Status</div>
            <div class="metric-value" style="font-size: 1.8rem;">{status_emoji} {status_text}</div>
        </div>
    """, unsafe_allow_html=True)

st.divider()

# Sidebar
with st.sidebar:
    st.header("📁 Data Management")
    
    # Backend status indicator - check dynamically
    backend_available = check_backend_health()
    
    if not backend_available:
        st.error("⚠️ Backend not available")
        st.code(f"Backend URL: {BACKEND_URL}", language=None)
        
        if st.button("🔄 Retry Connection"):
            st.rerun()
        
        st.divider()
        st.info("""
        **To start the backend:**
        1. Open a terminal
        2. Navigate to backend folder
        3. Run: `uvicorn api:app --reload`
        """)
        st.stop()
    else:
        st.success("✅ Backend Connected")
    
    st.divider()
    
    # Check for ongoing upload and show cancel button
    upload_status = get_upload_status()
    if upload_status.get("in_progress", False):
        st.warning(f"⏳ **Upload in Progress**")
        st.info(f"Processing: `{upload_status.get('current_file', 'Unknown file')}`")
        
        if st.button("🛑 Cancel Upload & Reset", type="secondary", use_container_width=True):
            with st.spinner("Cancelling and resetting..."):
                success, message = cancel_upload()
                if success:
                    st.success(message)
                    st.session_state.chat_history = []
                    st.session_state.uploaded_files = set()
                    time.sleep(1)  # Give backend time to reset
                    st.rerun()
                else:
                    st.error(message)
        
        st.markdown("---")
    
    # File uploader
    uploaded_file = st.file_uploader(
        "Upload Dataset (CSV/JSON)",
        type=['csv', 'json'],
        help="Upload a CSV or JSON file to analyze"
    )
    
    if uploaded_file is not None:
        # Create unique identifier for this file
        file_id = f"{uploaded_file.name}_{uploaded_file.size}"
        
        # Only upload if not already uploaded in this session
        if file_id not in st.session_state.uploaded_files:
            with st.spinner("📤 Uploading and processing... Using optimized chunking! ⚡"):
                success, message = upload_file_to_backend(uploaded_file)
                
                if success:
                    st.success(message)
                    # Mark file as uploaded
                    st.session_state.uploaded_files.add(file_id)
                    # Add to chat history
                    st.session_state.chat_history.append({
                        "role": "system",
                        "content": f"📊 Dataset '{uploaded_file.name}' uploaded successfully!"
                    })
                    st.rerun()
                else:
                    st.error(message)
                    # Add helpful tips
                    if "timed out" in message.lower():
                        st.warning("💡 **Tip:** Make sure Ollama is running: `ollama serve`")
                        st.info("For faster uploads, use a smaller/faster model like `llama3.2:1b`")
        else:
            st.info(f"✅ {uploaded_file.name} is already uploaded")
    
    st.divider()
    
    # Show uploaded datasets
    st.subheader("📊 Uploaded Datasets")
    datasets = get_datasets_from_backend()
    
    if datasets:
        for ds in datasets:
            with st.expander(f"{ds['filename']}"):
                st.write(f"**Type:** {ds['file_type']}")
                st.write(f"**Rows:** {ds['row_count']}")
                st.write(f"**Uploaded:** {ds['upload_date'][:10]}")
                
                # Add delete button for each dataset
                if st.button(f"🗑️ Delete {ds['filename']}", key=f"delete_{ds['id']}", type="secondary"):
                    with st.spinner(f"Deleting {ds['filename']}..."):
                        success, message = delete_dataset(ds['filename'])
                        if success:
                            st.success(message)
                            # Clear chat history if deleted dataset was active
                            st.session_state.chat_history = []
                            time.sleep(0.5)
                            st.rerun()
                        else:
                            st.error(message)
    else:
        st.info("No datasets uploaded yet")
    
    st.divider()
    
    # Dataset Selector - NEW FEATURE!
    st.subheader("🔄 Active Dataset")
    
    available_data = get_available_datasets()
    if available_data.get("success") and available_data.get("datasets"):
        available_datasets = available_data["datasets"]  # Use different variable name!
        current = available_data.get("current_dataset")
        
        # Show current active dataset
        if current:
            st.success(f"📍 Currently active: **{current}**")
        else:
            st.warning("⚠️ No dataset active. Upload or select one.")
        
        # Dataset selector
        dataset_names = [ds["name"] for ds in available_datasets]  # Use available_datasets
        
        if len(dataset_names) > 1:
            st.write("**Switch Dataset:**")
            
            # Create buttons for each dataset
            cols = st.columns(min(len(dataset_names), 3))
            for idx, ds_name in enumerate(dataset_names):
                col_idx = idx % 3
                with cols[col_idx]:
                    is_active = ds_name == current
                    button_type = "primary" if is_active else "secondary"
                    button_label = f"{'✅ ' if is_active else ''}{ds_name}"
                    
                    if st.button(button_label, key=f"switch_{ds_name}", type=button_type):
                        if not is_active:
                            with st.spinner(f"Switching to {ds_name}..."):
                                success, message = switch_dataset(ds_name)
                                if success:
                                    st.success(message)
                                    # Clear chat history when switching
                                    st.session_state.chat_history = []
                                    st.session_state.chat_history.append({
                                        "role": "system",
                                        "content": f"🔄 Switched to dataset: {ds_name}"
                                    })
                                    time.sleep(0.5)
                                    st.rerun()
                                else:
                                    st.error(message)
            
            st.caption(f"💡 {len(dataset_names)} dataset(s) available")
        else:
            st.info("Upload more datasets to switch between them")
    else:
        st.info("No datasets with vectorstores found. Upload a file to start!")
    
    st.divider()
    
    # System status
    st.subheader("⚙️ System Status")
    
    if st.button("Check Status"):
        status = get_system_status()
        
        if status:
            if status['ollama_connected']:
                st.success("✅ Ollama Connected")
            else:
                st.error("❌ Ollama Disconnected")
                st.error(status['ollama_status'])
            
            st.metric("Datasets Loaded", status['total_datasets'])
        else:
            st.error("Could not fetch status")
    
    st.divider()
    
    # Clear data button
    if st.button("🗑️ Clear All Data", type="secondary"):
        if st.session_state.chat_history or datasets:
            success, message = reset_backend()
            if success:
                st.session_state.chat_history = []
                st.session_state.uploaded_files = set()  # Clear uploaded files tracking
                st.success(message)
                st.rerun()
            else:
                st.error(message)

# Main interface with tabs
tab1, tab2, tab3 = st.tabs(["💬 Chat", "📊 Data Explorer", "📈 Analytics"])

# TAB 1: CHAT INTERFACE
with tab1:
    st.header("💬 Chat with Your Data")
    
    # Show current active dataset at the top
    current_ds = get_current_dataset()
    if current_ds:
        st.info(f"📊 **Querying dataset:** {current_ds}")
    else:
        st.warning("⚠️ **No active dataset.** Upload or select a dataset from the sidebar.")
    
    # Export chat history
    if st.session_state.chat_history:
        col_export1, col_export2 = st.columns([5, 1])
        with col_export2:
            chat_export = "\n\n".join([
                f"{'You' if msg['role'] == 'user' else 'TejSage AI'}: {msg['content']}"
                for msg in st.session_state.chat_history if msg['role'] != 'system'
            ])
            st.download_button(
                "📥 Export Chat",
                chat_export,
                file_name=f"chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )
    
    # Display chat history
    chat_container = st.container()
    
    with chat_container:
        if not st.session_state.chat_history:
            st.info("👋 Welcome! Upload a dataset from the sidebar and start asking questions about your data.")
            st.warning("⚠️ **Important**: TejSage AI is a dataset analysis tool. It only answers questions about uploaded data, not general knowledge questions.")
        else:
            for idx, message in enumerate(st.session_state.chat_history):
                role = message["role"]
                content = message["content"]
                timestamp = message.get("timestamp", "")
                
                if role == "user":
                    st.markdown(
                        f'''<div class="chat-message user-message">
                            <span style="color: white;">👤 <strong>You:</strong> {content}</span>
                            <div class="timestamp" style="color: rgba(255,255,255,0.7);">{timestamp}</div>
                        </div>''',
                        unsafe_allow_html=True
                    )
                elif role == "assistant":
                    response_time = message.get("response_time", 0)
                    time_str = f" • Response time: {response_time:.2f}s" if response_time > 0 else ""
                    st.markdown(
                        f'''<div class="chat-message assistant-message">
                            <span style="color: #1f1f1f;">🤖 <strong style="color: #667eea;">TejSage AI:</strong> {content}</span>
                            <div class="timestamp">{timestamp}{time_str}</div>
                        </div>''',
                        unsafe_allow_html=True
                    )
                else:  # system messages
                    st.info(content)
    
    # Chat input
    st.divider()
    
    # Use form to prevent auto-submission on rerun
    with st.form(key="chat_form", clear_on_submit=True):
        col1, col2 = st.columns([6, 1])
        
        with col1:
            user_question = st.text_input(
                "Ask a question about your data:",
                placeholder="e.g., What is the average value? Show me the top 5 entries...",
                label_visibility="collapsed",
                key="user_input"
            )
        
        with col2:
            send_button = st.form_submit_button("Send 🚀", type="primary", use_container_width=True)
    
    # Process question only when form is submitted
    if send_button and user_question:
        current_time = datetime.now().strftime("%I:%M %p")
        
        # Add user message to history
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_question,
            "timestamp": current_time
        })
        
        # Get response from backend
        with st.spinner("🤔 TejSage AI is thinking..."):
            response, response_time = query_backend(user_question)
        
        # Add assistant response to history
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": response,
            "timestamp": datetime.now().strftime("%I:%M %p"),
            "response_time": response_time
        })
        
        # Rerun to update chat
        st.rerun()
    
    # Sample questions in expander
    with st.expander("💡 Sample Questions to Try (Dataset-Specific Only)"):
        st.warning("⚠️ **Important**: TejSage AI only answers questions about your uploaded dataset. General knowledge questions will be refused.")
        st.markdown("""
        **✅ Good Questions (About Your Data):**
        - What is the total/average/sum of [column name]?
        - Show me the top 5 entries
        - What are the unique values in [column name]?
        - How many rows are in the dataset?
        - What columns are available?
        - Summarize the data for me
        - What is the maximum/minimum value?
        - Show me rows where [column] equals [value]
        - What patterns can you find in the data?
        
        **❌ Bad Questions (General Knowledge - Will Be Refused):**
        - What is the capital of France?
        - Who is the president?
        - How do I cook pasta?
        - What's the weather today?
        """)


# TAB 2: DATA EXPLORER
with tab2:
    st.header("📊 Data Explorer")
    
    if not datasets:
        st.info("📁 No datasets uploaded yet. Upload a CSV or JSON file from the sidebar to get started!")
    else:
        st.subheader("Uploaded Datasets")
        
        # Dataset selector
        dataset_names = [ds['filename'] for ds in datasets]
        selected_dataset = st.selectbox("Select a dataset to explore:", dataset_names)
        
        if selected_dataset:
            selected_ds = next(ds for ds in datasets if ds['filename'] == selected_dataset)
            
            # Dataset Info
            col1, col2, col3 = st.columns(3)
            col1.metric("📄 File Type", selected_ds['file_type'].upper())
            col2.metric("📋 Total Rows", selected_ds['row_count'])
            col3.metric("📅 Uploaded", selected_ds['upload_date'][:10])
            
            st.divider()
            
            # Try to get actual data from backend
            try:
                response = requests.get(f"{BACKEND_URL}/datasets/{selected_ds['id']}/preview", timeout=5)
                if response.status_code == 200:
                    data = response.json().get('data', [])
                    if data:
                        df = pd.DataFrame(data)
                        
                        st.subheader("📋 Data Preview")
                        st.dataframe(df, use_container_width=True)
                        
                        st.divider()
                        
                        # Basic statistics for numeric columns
                        numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
                        if len(numeric_cols) > 0:
                            st.subheader("📊 Quick Statistics")
                            
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                st.write("**Numeric Columns Summary:**")
                                st.dataframe(df[numeric_cols].describe(), use_container_width=True)
                            
                            with col2:
                                # Create a simple chart
                                chart_type = st.radio("Chart Type:", ["Bar Chart", "Line Chart", "Pie Chart"], horizontal=True)
                                
                                if len(numeric_cols) > 0:
                                    selected_col = st.selectbox("Select column:", numeric_cols)
                                    
                                    if chart_type == "Bar Chart":
                                        fig = px.bar(df.head(10), y=selected_col, title=f"{selected_col} - Top 10 Rows")
                                        st.plotly_chart(fig, use_container_width=True)
                                    
                                    elif chart_type == "Line Chart":
                                        fig = px.line(df.head(20), y=selected_col, title=f"{selected_col} Trend")
                                        st.plotly_chart(fig, use_container_width=True)
                                    
                                    elif chart_type == "Pie Chart" and len(df) <= 10:
                                        fig = px.pie(df, values=selected_col, names=df.index, title=f"{selected_col} Distribution")
                                        st.plotly_chart(fig, use_container_width=True)
                else:
                    st.warning("Unable to preview data. The dataset is stored but preview is not available.")
            except:
                st.info("💡 Data preview requires backend support. Your data is safely stored and queryable via chat!")

# TAB 3: ANALYTICS
with tab3:
    st.header("📈 Performance Analytics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Session Statistics")
        
        st.metric("Total Queries", st.session_state.query_count)
        st.metric("Total Datasets", len(datasets) if datasets else 0)
        st.metric("Session Duration", f"{session_duration:.1f} minutes")
        
        if st.session_state.response_times:
            st.metric("Fastest Response", f"{min(st.session_state.response_times):.2f}s")
            st.metric("Slowest Response", f"{max(st.session_state.response_times):.2f}s")
            st.metric("Average Response", f"{avg_response_time:.2f}s")
    
    with col2:
        st.subheader("⚡ Response Time Trend")
        
        if st.session_state.response_times:
            # Create response time chart
            response_df = pd.DataFrame({
                'Query #': range(1, len(st.session_state.response_times) + 1),
                'Response Time (s)': st.session_state.response_times
            })
            
            fig = px.line(
                response_df,
                x='Query #',
                y='Response Time (s)',
                title='Response Time Over Queries',
                markers=True
            )
            fig.update_layout(
                xaxis_title="Query Number",
                yaxis_title="Response Time (seconds)",
                hovermode='x unified'
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("📊 No query data yet. Start asking questions to see performance metrics!")
    
    st.divider()
    
    # System Information
    st.subheader("🖥️ System Information")
    
    if status:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown(f"""
                <div class="info-box">
                    <strong>🤖 AI Model Status</strong><br>
                    Status: {'🟢 Connected' if status.get('ollama_connected') else '🔴 Disconnected'}<br>
                    Message: {status.get('ollama_status', 'Unknown')}
                </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
                <div class="info-box">
                    <strong>💾 Database Status</strong><br>
                    Status: {'🟢 Ready' if status.get('database_ready') else '🔴 Not Ready'}<br>
                    Datasets: {status.get('total_datasets', 0)}
                </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
                <div class="info-box">
                    <strong>🌐 Backend Status</strong><br>
                    URL: {BACKEND_URL}<br>
                    Status: 🟢 Connected
                </div>
            """, unsafe_allow_html=True)

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: #888; font-size: 0.9rem;'>
    <p>🤖 TejSage AI - Built for PromptIQ Internship Challenge | Powered by Ollama & LangChain</p>
    <p style='font-size: 0.8rem; margin-top: -10px;'>FastAPI • Streamlit • ChromaDB • SQLite • Docker Ready</p>
</div>
""", unsafe_allow_html=True)
