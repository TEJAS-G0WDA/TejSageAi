"""
Backend Application for TejSage AI
Core logic for data processing and LLM integration
"""

import pandas as pd
import json
from database import DatabaseHandler
from llm_handler import LLMHandler

class TejSageBackend:
    def __init__(self):
        self.db = DatabaseHandler()
        self.llm = LLMHandler()
        
        print("\n" + "="*60)
        print("🚀 TejSage AI Backend Started")
        print("� Mode: Multi-Dataset with Persistence")
        print("🔄 Datasets are saved and can be switched between")
        print("="*60)
        
        # Check for existing datasets
        self._check_existing_datasets()
        
    def process_uploaded_file(self, file, filename):
        """Process uploaded CSV or JSON file - saves to both DB and vectorstore"""
        try:
            # Determine file type
            file_type = filename.split('.')[-1].lower()
            
            # Read file into DataFrame
            if file_type == 'csv':
                df = pd.read_csv(file)
            elif file_type == 'json':
                df = pd.read_json(file)
            else:
                return False, "Unsupported file type. Please upload CSV or JSON."
            
            # Validate DataFrame
            if df.empty:
                return False, "The uploaded file is empty."
            
            print(f"\n📁 Processing {filename}...")
            print(f"   Rows: {len(df)}, Columns: {len(df.columns)}")
            print(f"   Columns: {', '.join(df.columns.tolist())}")
            
            # Save to database
            dataset_id = self.db.save_dataset(filename, file_type, df)
            print(f"✅ Saved to database (ID: {dataset_id})")
            
            # Convert DataFrame to text format for vectorstore
            data_text = self._dataframe_to_text(df, filename)
            
            # Create vectorstore for this dataset (separate directory)
            num_chunks = self.llm.create_vectorstore_from_data(data_text, filename)
            
            return True, f"Successfully uploaded {filename}! Created {num_chunks} knowledge chunks. Dataset is now active!"
            
        except Exception as e:
            return False, f"Error processing file: {str(e)}"
    
    def _dataframe_to_text(self, df, filename):
        """Convert DataFrame to formatted text for LLM"""
        text_lines = []
        text_lines.append(f"{'='*60}")
        text_lines.append(f"DATASET: {filename}")
        text_lines.append(f"COLUMNS: {', '.join(df.columns.tolist())}")
        text_lines.append(f"TOTAL ROWS: {len(df)}")
        text_lines.append(f"{'='*60}\n")
        
        text_lines.append("DATA ROWS:")
        for idx, row in df.iterrows():
            row_str = f"Row {idx + 1}: " + " | ".join(f"{col}={row[col]}" for col in df.columns)
            text_lines.append(row_str)
        
        return "\n".join(text_lines)
    
    def _check_existing_datasets(self):
        """Check for existing datasets on startup"""
        try:
            # Get datasets from vectorstore
            vectorstore_datasets = self.llm.list_available_datasets()
            
            if vectorstore_datasets:
                print(f"\n📊 Found {len(vectorstore_datasets)} existing dataset(s):")
                for ds in vectorstore_datasets:
                    print(f"   - {ds}")
                
                # Auto-load the first dataset
                first_dataset = vectorstore_datasets[0]
                success, msg = self.llm.load_dataset(first_dataset)
                if success:
                    print(f"✅ Auto-loaded: {first_dataset}")
                    print(f"💡 You can switch datasets using the UI\n")
            else:
                print("\n📁 No existing datasets found. Upload a file to get started!\n")
        except Exception as e:
            print(f"⚠️ Error checking existing datasets: {e}\n")
    
    def switch_dataset(self, dataset_name):
        """Switch to a different dataset"""
        return self.llm.load_dataset(dataset_name)
    
    def get_available_datasets(self):
        """Get list of datasets with vectorstores"""
        vectorstore_datasets = self.llm.list_available_datasets()
        db_datasets = self.db.get_all_datasets()
        
        # Combine info
        datasets = []
        for vs_name in vectorstore_datasets:
            # Find matching DB entry
            db_match = next((ds for ds in db_datasets if ds[1] == vs_name), None)
            datasets.append({
                "name": vs_name,
                "is_active": vs_name == self.llm.get_current_dataset(),
                "has_vectorstore": True,
                "db_info": {
                    "file_type": db_match[3] if db_match else "unknown",
                    "row_count": db_match[4] if db_match else 0
                } if db_match else None
            })
        
        return datasets
    
    def get_current_dataset(self):
        """Get currently active dataset name"""
        return self.llm.get_current_dataset()
    
    def get_uploaded_datasets(self):
        """Get list of all uploaded datasets"""
        return self.db.get_all_datasets()
    
    def query_data(self, question):
        """Query the LLM with a question about the data"""
        return self.llm.query(question)
    
    def reset_all_data(self):
        """Clear all data and reset the system"""
        self.db.clear_all_data()
        self.llm.reset_vectorstore()
        return "All data has been cleared!"
    
    def delete_dataset(self, dataset_name):
        """Delete a specific dataset from both database and vectorstore"""
        print(f"\n🗑️ Deleting dataset: {dataset_name}")
        
        # Delete from database
        db_success, db_msg = self.db.delete_dataset(dataset_name)
        if not db_success:
            return False, db_msg
        
        # Delete from vectorstore
        vs_success, vs_msg = self.llm.delete_dataset_vectorstore(dataset_name)
        
        # If vectorstore doesn't exist, that's okay (might have been manually deleted)
        print(f"✅ Dataset '{dataset_name}' deleted successfully\n")
        
        return True, f"Dataset '{dataset_name}' deleted successfully!"
    
    def check_system_status(self):
        """Check if all components are working"""
        ollama_ok, ollama_msg = self.llm.check_ollama_connection()
        
        datasets = self.db.get_all_datasets()
        
        status = {
            "ollama_status": ollama_msg,
            "ollama_connected": ollama_ok,
            "total_datasets": len(datasets),
            "database_ready": True
        }
        
        return status

if __name__ == "__main__":
    # Test the backend
    backend = TejSageBackend()
    status = backend.check_system_status()
    print("System Status:", json.dumps(status, indent=2))
