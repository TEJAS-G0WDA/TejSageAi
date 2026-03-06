"""
LLM Handler for TejSage AI
Manages Ollama integration and RAG (Retrieval Augmented Generation) pipeline
"""

from langchain_community.llms import Ollama
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.docstore.document import Document
import os

class LLMHandler:
    def __init__(self, model_name="phi3:mini", base_db_path="./chroma_db"):
        """Initialize LLM handler with Ollama"""
        self.model_name = model_name
        self.base_db_path = base_db_path
        self.current_dataset = None  # Track which dataset is active
        
        # Determine Ollama base URL (host.docker.internal for Docker, localhost for local)
        ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        if os.path.exists("/.dockerenv"):  # Running in Docker
            ollama_base_url = "http://host.docker.internal:11434"
        
        # Initialize Ollama LLM
        self.llm = Ollama(
            model=model_name,
            temperature=0.3,
            num_ctx=2048,  # Context window size for 4GB VRAM
            base_url=ollama_base_url
        )
        
        # Initialize embeddings with same model
        self.embeddings = OllamaEmbeddings(
            model=model_name,
            base_url=ollama_base_url
        )
        
        # Vector store - PERSISTED per dataset
        self.vectorstore = None
        self.qa_chain = None
        
        # Create base directory if it doesn't exist
        os.makedirs(self.base_db_path, exist_ok=True)
        
        print("\n✅ LLM Handler initialized (multi-dataset mode with persistence)")
        print(f"📁 Base vector store path: {self.base_db_path}")
    
    def create_vectorstore_from_data(self, data_text, dataset_name="dataset"):
        """Create vector store from dataset text - saved to separate directory per dataset"""
        import time
        import shutil
        start_time = time.time()
        
        # Create unique directory for this dataset
        dataset_dir = os.path.join(self.base_db_path, dataset_name)
        
        print(f"\n{'='*60}")
        print(f"Starting vectorstore creation for {dataset_name}...")
        print(f"Data size: {len(data_text)} characters")
        print(f"📁 Vector store path: {dataset_dir}")
        
        # Clear old vectorstore for THIS dataset only (if exists)
        if os.path.exists(dataset_dir):
            print(f"🗑️ Clearing old vectorstore for {dataset_name}...")
            try:
                shutil.rmtree(dataset_dir)
            except Exception as e:
                print(f"⚠️ Could not delete old vectorstore: {e}")
        
        # AGGRESSIVE optimization for speed
        # Fewer, larger chunks = much faster embedding creation
        if len(data_text) < 2000:
            # Tiny dataset - use single chunk
            chunk_size = 2000
            chunk_overlap = 0
            print(f"🚀 Tiny dataset: Using single chunk for maximum speed")
        elif len(data_text) < 10000:
            # Small dataset - use very large chunks
            chunk_size = 2000
            chunk_overlap = 200
            print(f"⚡ Small dataset: Using large chunks for fast processing")
        else:
            # Larger dataset - balanced approach
            chunk_size = 1000
            chunk_overlap = 100
            print(f"📊 Large dataset: Using balanced chunking")
        
        # Split text into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", " ", ""]
        )
        
        # Create documents
        chunks = text_splitter.split_text(data_text)
        documents = [
            Document(page_content=chunk, metadata={"source": dataset_name})
            for chunk in chunks
        ]
        
        chunk_time = time.time() - start_time
        print(f"✓ Created {len(documents)} chunks in {chunk_time:.2f}s")
        
        # Create or update vector store
        try:
            embedding_start = time.time()
            print(f"⏳ Creating embeddings with {self.model_name}...")
            print(f"   Processing {len(documents)} chunk(s) - optimized chunking saves time!")
            if len(documents) == 1:
                print(f"   ⚡ Single chunk: ~3-5 seconds")
            elif len(documents) <= 3:
                print(f"   ⚡ Estimated: {len(documents) * 2}-{len(documents) * 4} seconds")
            else:
                print(f"   Estimated: {len(documents) * 2}-{len(documents) * 5} seconds")
            
            # Create NEW vectorstore for this dataset (persisted to disk)
            print(f"✨ Creating vectorstore for {dataset_name}...")
            self.vectorstore = Chroma.from_documents(
                documents=documents,
                embedding=self.embeddings,
                persist_directory=dataset_dir  # Separate directory per dataset!
            )
            
            # Set as current active dataset
            self.current_dataset = dataset_name
            
            embedding_time = time.time() - embedding_start
            print(f"✓ Embeddings created in {embedding_time:.2f}s ({embedding_time/len(documents):.2f}s per chunk)")
            
            # Create QA chain
            self._create_qa_chain()
            
            total_time = time.time() - start_time
            print(f"✓ Vectorstore ready! Total time: {total_time:.2f}s")
            print(f"{'='*60}\n")
            
            return len(documents)
        except Exception as e:
            error_msg = str(e)
            print(f"❌ Error creating vectorstore: {error_msg}")
            
            # Provide helpful error messages
            if "Connection" in error_msg or "connect" in error_msg.lower():
                print("💡 TIP: Make sure Ollama is running with 'ollama serve'")
            elif "model" in error_msg.lower():
                print(f"💡 TIP: Make sure model is downloaded: 'ollama pull {self.model_name}'")
            
            raise Exception(f"Vectorstore creation failed: {error_msg}")
    
    def _create_qa_chain(self):
        """Create the QA chain with custom prompt"""
        template = """You are TejSage AI, a helpful data analysis assistant.

You have access to data from uploaded datasets. Use ONLY the information provided in the Context below to answer questions.

Context from dataset:
{context}

Question: {question}

Instructions:
- Answer based ONLY on the Context above
- If the answer is not in the Context, say "I don't have enough information in the uploaded datasets to answer this question."
- Be direct and specific with values from the data
- For calculations, show your work

Answer:"""

        prompt = PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
        
        self.qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.vectorstore.as_retriever(
                search_type="similarity",
                search_kwargs={"k": 10}  # Retrieve top 10 relevant chunks for better context
            ),
            return_source_documents=True,
            chain_type_kwargs={"prompt": prompt}
        )
    
    def query(self, question):
        """Query the LLM with a question"""
        if self.qa_chain is None:
            return "Please upload a dataset first before asking questions."
        
        if self.vectorstore is None:
            return "Vector store not initialized. Please upload a dataset first."
        
        print(f"\n{'='*60}")
        print(f"📝 Query: {question}")
        
        # Check vectorstore has data
        try:
            collection = self.vectorstore._collection
            count = collection.count()
            print(f"📊 Vector store has {count} embeddings")
            if count == 0:
                return "No data found in vector store. Please upload a dataset first."
        except Exception as e:
            print(f"⚠️ Could not check vectorstore: {e}")
        
        # Pre-check: Detect obviously non-dataset questions
        question_lower = question.lower()
        general_keywords = [
            'capital of', 'president of', 'who is the president', 
            'famous person', 'celebrity', 'movie star',
            'how to cook', 'recipe for', 'weather in', 'news about',
            'meaning of life', 'tell me a joke'
        ]
        
        # Check for obvious general knowledge questions (but allow dataset questions)
        if any(keyword in question_lower for keyword in general_keywords):
            dataset_keywords = ['data', 'dataset', 'row', 'column', 'total', 'average', 
                              'sum', 'count', 'max', 'min', 'show', 'list']
            if not any(keyword in question_lower for keyword in dataset_keywords):
                return "I can only answer questions about the uploaded dataset. Please ask questions related to your data."
        
        try:
            print("🔍 Searching vectorstore...")
            result = self.qa_chain.invoke({"query": question})
            answer = result["result"]
            
            # Log retrieved documents for debugging
            if "source_documents" in result:
                docs = result["source_documents"]
                print(f"✓ Retrieved {len(docs)} relevant chunks")
                for i, doc in enumerate(docs[:2], 1):  # Show first 2
                    preview = doc.page_content[:100].replace('\n', ' ')
                    print(f"  Chunk {i}: {preview}...")
            
            print(f"💬 Answer: {answer[:200]}..." if len(answer) > 200 else f"💬 Answer: {answer}")
            print(f"{'='*60}\n")
            
            return answer
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            print(f"{'='*60}\n")
            return f"Error processing query: {str(e)}"
    
    def simple_query(self, question, context=""):
        """Simple query without RAG (direct LLM call)"""
        prompt = f"""You are TejSage AI, an intelligent assistant.

Context: {context}

Question: {question}

Answer:"""
        
        try:
            response = self.llm.invoke(prompt)
            return response
        except Exception as e:
            return f"Error: {str(e)}"
    
    def reset_vectorstore(self):
        """Clear all vector stores"""
        import shutil
        print("\n🗑️ Clearing all vectorstores...")
        self.vectorstore = None
        self.qa_chain = None
        self.current_dataset = None
        
        # Delete entire chroma_db directory
        if os.path.exists(self.base_db_path):
            try:
                shutil.rmtree(self.base_db_path)
                os.makedirs(self.base_db_path, exist_ok=True)
                print("✅ All vectorstores cleared!\n")
            except Exception as e:
                print(f"⚠️ Could not fully clear vectorstores: {e}\n")
        else:
            print("✅ No vectorstores to clear.\n")
    
    def delete_dataset_vectorstore(self, dataset_name):
        """Delete a specific dataset's vectorstore"""
        import shutil
        
        dataset_dir = os.path.join(self.base_db_path, dataset_name)
        
        if not os.path.exists(dataset_dir):
            print(f"⚠️ Vectorstore for '{dataset_name}' not found")
            return False, f"Vectorstore for '{dataset_name}' does not exist"
        
        try:
            # If this is the current active dataset, clear it
            if self.current_dataset == dataset_name:
                self.vectorstore = None
                self.qa_chain = None
                self.current_dataset = None
                print(f"🔄 Cleared active dataset: {dataset_name}")
            
            # Delete the vectorstore directory
            shutil.rmtree(dataset_dir)
            print(f"✅ Deleted vectorstore for '{dataset_name}'")
            
            return True, f"Vectorstore for '{dataset_name}' deleted successfully"
        except Exception as e:
            print(f"❌ Error deleting vectorstore: {e}")
            return False, f"Error deleting vectorstore: {str(e)}"
    
    def load_dataset(self, dataset_name):
        """Load a specific dataset's vectorstore"""
        dataset_dir = os.path.join(self.base_db_path, dataset_name)
        
        if not os.path.exists(dataset_dir):
            return False, f"Dataset '{dataset_name}' not found. Please upload it first."
        
        print(f"\n📂 Loading dataset: {dataset_name}")
        print(f"   Path: {dataset_dir}")
        
        try:
            # Load the vectorstore for this dataset
            self.vectorstore = Chroma(
                persist_directory=dataset_dir,
                embedding_function=self.embeddings
            )
            
            # Verify it loaded
            try:
                count = self.vectorstore._collection.count()
                print(f"✅ Loaded {count} embeddings for {dataset_name}")
            except:
                pass
            
            # Create QA chain
            self._create_qa_chain()
            
            # Set as current dataset
            self.current_dataset = dataset_name
            print(f"✅ Active dataset: {dataset_name}\n")
            
            return True, f"Successfully loaded {dataset_name}"
        
        except Exception as e:
            print(f"❌ Error loading dataset: {e}\n")
            return False, f"Error loading dataset: {str(e)}"
    
    def list_available_datasets(self):
        """List all datasets with vectorstores"""
        if not os.path.exists(self.base_db_path):
            print(f"⚠️ Base path doesn't exist: {self.base_db_path}")
            return []
        
        datasets = []
        try:
            for item in os.listdir(self.base_db_path):
                item_path = os.path.join(self.base_db_path, item)
                if os.path.isdir(item_path):
                    # Check if it has chroma.sqlite3 (valid vectorstore)
                    chroma_db = os.path.join(item_path, "chroma.sqlite3")
                    if os.path.exists(chroma_db):
                        datasets.append(item)
                        print(f"✓ Found dataset: {item}")
        except Exception as e:
            print(f"⚠️ Error listing datasets: {e}")
        
        print(f"📊 Total datasets found: {len(datasets)}")
        return datasets
    
    def get_current_dataset(self):
        """Get the currently active dataset name"""
        return self.current_dataset
    
    def check_ollama_connection(self):
        """Check if Ollama is running and accessible"""
        try:
            print(f"Testing Ollama connection to {self.llm.base_url}...")
            # Simple test - just invoke with minimal text
            response = self.llm.invoke("Hi", num_predict=1)
            print(f"Ollama connection successful! Response: {response[:50]}")
            return True, "Ollama is connected!"
        except Exception as e:
            error_msg = str(e)
            print(f"Ollama connection failed: {error_msg}")
            
            # Provide specific error messages
            if "Connection refused" in error_msg or "Failed to establish" in error_msg:
                return False, "Ollama is not running. Start it with 'ollama serve'"
            elif "model" in error_msg.lower() and "not found" in error_msg.lower():
                return False, f"Model '{self.model_name}' not found. Run 'ollama pull {self.model_name}'"
            else:
                return False, f"Ollama error: {error_msg}"
