"""
Database handler for TejSage AI
Manages SQLite database operations for storing uploaded datasets
"""

import sqlite3
import json
import pandas as pd
from datetime import datetime
import os

class DatabaseHandler:
    def __init__(self, db_path="data/tejsage.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Table to store metadata about uploaded datasets
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS datasets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                upload_date TEXT NOT NULL,
                file_type TEXT NOT NULL,
                row_count INTEGER,
                columns TEXT
            )
        ''')
        
        # Table to store actual data rows
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS dataset_rows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dataset_id INTEGER,
                row_data TEXT NOT NULL,
                FOREIGN KEY (dataset_id) REFERENCES datasets(id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_dataset(self, filename, file_type, df):
        """Save uploaded dataset to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Save metadata
        columns = json.dumps(df.columns.tolist())
        upload_date = datetime.now().isoformat()
        
        cursor.execute('''
            INSERT INTO datasets (filename, upload_date, file_type, row_count, columns)
            VALUES (?, ?, ?, ?, ?)
        ''', (filename, upload_date, file_type, len(df), columns))
        
        dataset_id = cursor.lastrowid
        
        # Save rows
        for _, row in df.iterrows():
            row_data = json.dumps(row.to_dict(), default=str)
            cursor.execute('''
                INSERT INTO dataset_rows (dataset_id, row_data)
                VALUES (?, ?)
            ''', (dataset_id, row_data))
        
        conn.commit()
        conn.close()
        
        return dataset_id
    
    def get_all_datasets(self):
        """Retrieve all uploaded datasets metadata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, filename, upload_date, file_type, row_count FROM datasets')
        datasets = cursor.fetchall()
        
        conn.close()
        return datasets
    
    def get_dataset_by_id(self, dataset_id):
        """Retrieve a specific dataset with all its rows"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get metadata
        cursor.execute('SELECT filename, columns FROM datasets WHERE id = ?', (dataset_id,))
        result = cursor.fetchone()
        
        if not result:
            conn.close()
            return None
        
        filename, columns = result
        columns = json.loads(columns)
        
        # Get rows
        cursor.execute('SELECT row_data FROM dataset_rows WHERE dataset_id = ?', (dataset_id,))
        rows = cursor.fetchall()
        
        conn.close()
        
        # Reconstruct dataframe
        data = [json.loads(row[0]) for row in rows]
        df = pd.DataFrame(data, columns=columns)
        
        return df
    
    def get_all_data_as_text(self):
        """Get all data as formatted text for LLM context"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, filename, columns FROM datasets')
        datasets = cursor.fetchall()
        
        if not datasets:
            conn.close()
            return ""
        
        text_data = []
        
        for dataset_id, filename, columns in datasets:
            columns_list = json.loads(columns)
            text_data.append(f"\n{'='*60}")
            text_data.append(f"DATASET: {filename}")
            text_data.append(f"COLUMNS: {', '.join(str(col) for col in columns_list)}")
            text_data.append(f"{'='*60}\n")
            
            cursor.execute('SELECT row_data FROM dataset_rows WHERE dataset_id = ? LIMIT 1000', (dataset_id,))
            rows = cursor.fetchall()
            
            text_data.append("DATA ROWS:")
            for idx, row in enumerate(rows, 1):
                row_dict = json.loads(row[0])
                # Format as structured data with row numbers
                row_str = f"Row {idx}: " + " | ".join(f"{k}={v}" for k, v in row_dict.items())
                text_data.append(row_str)
            
            text_data.append("")  # Empty line between datasets
        
        conn.close()
        
        result = "\n".join(text_data)
        print(f"\n📊 Prepared {len(text_data)} lines of data for vectorstore")
        print(f"   First 200 chars: {result[:200]}...\n")
        return result
    
    def clear_all_data(self):
        """Clear all data from the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM dataset_rows')
        cursor.execute('DELETE FROM datasets')
        
        conn.commit()
        conn.close()
    
    def delete_dataset(self, filename):
        """Delete a specific dataset by filename"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get dataset ID
        cursor.execute('SELECT id FROM datasets WHERE filename = ?', (filename,))
        result = cursor.fetchone()
        
        if not result:
            conn.close()
            return False, "Dataset not found in database"
        
        dataset_id = result[0]
        
        # Delete rows first (foreign key constraint)
        cursor.execute('DELETE FROM dataset_rows WHERE dataset_id = ?', (dataset_id,))
        
        # Delete dataset metadata
        cursor.execute('DELETE FROM datasets WHERE id = ?', (dataset_id,))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Deleted dataset '{filename}' from database")
        return True, f"Dataset '{filename}' deleted successfully"
