"""
FastAPI Backend Server for TejSage AI
RESTful API endpoints for chatbot operations
"""

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import uvicorn
import io

from app import TejSageBackend

# Initialize FastAPI app
app = FastAPI(
    title="TejSage AI API",
    description="AI-powered chatbot for dataset Q&A",
    version="1.0.0"
)

# Add CORS middleware to allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize backend
backend = TejSageBackend()

# Upload state tracker
upload_state = {
    "in_progress": False,
    "cancel_requested": False,
    "current_file": None
}

# Lifecycle events for cleanup
@app.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown"""
    try:
        if hasattr(backend.llm_handler, 'vectorstore') and backend.llm_handler.vectorstore:
            backend.llm_handler.vectorstore = None
        print("✅ Resources cleaned up successfully")
    except Exception as e:
        print(f"⚠️ Cleanup warning: {e}")

# Pydantic models for request/response
class QueryRequest(BaseModel):
    question: str

class QueryResponse(BaseModel):
    answer: str

class StatusResponse(BaseModel):
    ollama_status: str
    ollama_connected: bool
    total_datasets: int
    database_ready: bool

class DatasetInfo(BaseModel):
    id: int
    filename: str
    upload_date: str
    file_type: str
    row_count: int

class MessageResponse(BaseModel):
    success: bool
    message: str


# API Endpoints

@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {
        "service": "TejSage AI API",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "TejSage AI"}

@app.post("/upload", response_model=MessageResponse)
async def upload_dataset(file: UploadFile = File(...)):
    """
    Upload a CSV or JSON dataset
    
    Args:
        file: Uploaded file (CSV or JSON)
    
    Returns:
        Success message with processing details
    """
    try:
        # Mark upload as in progress
        upload_state["in_progress"] = True
        upload_state["cancel_requested"] = False
        upload_state["current_file"] = file.filename
        
        print(f"\n📤 Upload started: {file.filename}")
        
        # Read file contents
        contents = await file.read()
        file_obj = io.BytesIO(contents)
        
        # Process the file
        success, message = backend.process_uploaded_file(file_obj, file.filename)
        
        # Mark upload as complete
        upload_state["in_progress"] = False
        upload_state["current_file"] = None
        
        if not success:
            raise HTTPException(status_code=400, detail=message)
        
        print(f"✅ Upload completed: {file.filename}\n")
        return MessageResponse(success=True, message=message)
    
    except HTTPException:
        upload_state["in_progress"] = False
        upload_state["current_file"] = None
        raise
    except Exception as e:
        upload_state["in_progress"] = False
        upload_state["current_file"] = None
        print(f"❌ Upload failed: {str(e)}\n")
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")

@app.post("/query", response_model=QueryResponse)
async def query_data(request: QueryRequest):
    """
    Query the chatbot with a question about uploaded data
    
    Args:
        request: QueryRequest with question field
    
    Returns:
        Answer from the LLM
    """
    try:
        answer = backend.query_data(request.question)
        return QueryResponse(answer=answer)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.get("/datasets", response_model=List[DatasetInfo])
async def get_datasets():
    """
    Get list of all uploaded datasets
    
    Returns:
        List of dataset metadata
    """
    try:
        datasets = backend.get_uploaded_datasets()
        
        dataset_list = [
            DatasetInfo(
                id=ds[0],
                filename=ds[1],
                upload_date=ds[2],
                file_type=ds[3],
                row_count=ds[4]
            )
            for ds in datasets
        ]
        
        return dataset_list
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching datasets: {str(e)}")

@app.get("/status", response_model=StatusResponse)
async def get_status():
    """
    Get system status (Ollama connection, database, etc.)
    
    Returns:
        System status information
    """
    try:
        status = backend.check_system_status()
        
        return StatusResponse(
            ollama_status=status['ollama_status'],
            ollama_connected=status['ollama_connected'],
            total_datasets=status['total_datasets'],
            database_ready=status['database_ready']
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error checking status: {str(e)}")
@app.get("/upload-status")
async def get_upload_status():
    """
    Get current upload status
    
    Returns:
        Upload state information
    """
    return {
        "in_progress": upload_state["in_progress"],
        "current_file": upload_state["current_file"],
        "cancel_requested": upload_state["cancel_requested"]
    }

@app.post("/cancel-upload", response_model=MessageResponse)
async def cancel_upload():
    """
    Cancel/abort current upload and clear all data
    
    This will reset the system and stop any ongoing processing
    
    Returns:
        Success message
    """
    try:
        print("\n⚠️ CANCEL REQUESTED - Resetting system...")
        
        # Mark cancel as requested
        upload_state["cancel_requested"] = True
        
        # Force reset everything
        backend.reset_all_data()
        
        # Clear upload state
        upload_state["in_progress"] = False
        upload_state["current_file"] = None
        upload_state["cancel_requested"] = False
        
        print("✅ System reset complete\n")
        
        return MessageResponse(
            success=True, 
            message="Upload cancelled and system reset successfully!"
        )
    
    except Exception as e:
        print(f"❌ Cancel failed: {str(e)}\n")
        raise HTTPException(status_code=500, detail=f"Error cancelling upload: {str(e)}")
@app.delete("/reset", response_model=MessageResponse)
async def reset_data():
    """
    Clear all data and reset the system
    
    Returns:
        Success message
    """
    try:
        message = backend.reset_all_data()
        return MessageResponse(success=True, message=message)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error resetting data: {str(e)}")

@app.delete("/dataset/{dataset_name}", response_model=MessageResponse)
async def delete_dataset(dataset_name: str):
    """
    Delete a specific dataset from both database and vectorstore
    
    Args:
        dataset_name: Name of the dataset to delete
    
    Returns:
        Success message
    """
    try:
        success, message = backend.delete_dataset(dataset_name)
        
        if not success:
            raise HTTPException(status_code=404, detail=message)
        
        return MessageResponse(success=True, message=message)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting dataset: {str(e)}")

@app.get("/datasets/available")
async def get_available_datasets():
    """
    Get list of all datasets with vectorstores (can be queried)
    
    Returns:
        List of datasets with their status
    """
    try:
        datasets = backend.get_available_datasets()
        return {
            "success": True,
            "datasets": datasets,
            "current_dataset": backend.get_current_dataset()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting datasets: {str(e)}")

@app.post("/dataset/switch")
async def switch_active_dataset(dataset_name: str):
    """
    Switch to a different dataset for querying
    
    Args:
        dataset_name: Name of the dataset to switch to
    
    Returns:
        Success message
    """
    try:
        success, message = backend.switch_dataset(dataset_name)
        if not success:
            raise HTTPException(status_code=400, detail=message)
        
        return MessageResponse(success=True, message=message)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error switching dataset: {str(e)}")

@app.get("/dataset/current")
async def get_current_dataset():
    """
    Get the currently active dataset
    
    Returns:
        Current dataset name
    """
    try:
        current = backend.get_current_dataset()
        return {
            "success": True,
            "current_dataset": current,
            "has_active_dataset": current is not None
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting current dataset: {str(e)}")

@app.get("/datasets/{dataset_id}/preview")
async def preview_dataset(dataset_id: int):
    """
    Get a preview of a specific dataset
    
    Args:
        dataset_id: ID of the dataset to preview
        
    Returns:
        Dataset preview with first 100 rows
    """
    try:
        df = backend.db.get_dataset_by_id(dataset_id)
        
        if df is None:
            raise HTTPException(status_code=404, detail="Dataset not found")
        
        # Return first 100 rows as JSON
        preview_data = df.head(100).to_dict(orient='records')
        
        return {
            "success": True,
            "dataset_id": dataset_id,
            "total_rows": len(df),
            "preview_rows": len(preview_data),
            "columns": list(df.columns),
            "data": preview_data
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error previewing dataset: {str(e)}")

@app.get("/test-ollama")
async def test_ollama():
    """
    Test Ollama connection and model availability
    
    Returns:
        Detailed diagnostics about Ollama status
    """
    try:
        import time
        start = time.time()
        
        # Test connection
        connected, message = backend.llm.check_ollama_connection()
        response_time = time.time() - start
        
        return {
            "connected": connected,
            "message": message,
            "model": backend.llm.model_name,
            "response_time": f"{response_time:.2f}s",
            "base_url": backend.llm.llm.base_url if hasattr(backend.llm.llm, 'base_url') else "unknown"
        }
    except Exception as e:
        return {
            "connected": False,
            "message": f"Error testing Ollama: {str(e)}",
            "model": "unknown",
            "response_time": "N/A",
            "base_url": "unknown"
        }


# Run the server
if __name__ == "__main__":
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
