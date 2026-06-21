"""
Retriever node: searches scientific corpus and returns relevant documents
"""
import os
from typing import Dict, Any, List
import faiss
import numpy as np
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document
import pdfplumber
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

class CorpusRetriever:
    """Manages corpus indexing and retrieval"""
    
    def __init__(self, corpus_path: str, index_path: str):
        self.corpus_path = Path(corpus_path)
        self.index_path = Path(index_path)
        self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
        self.vectorstore = None
        
    def build_index(self):
        """Build FAISS index from corpus"""
        print("Building index from corpus...")
        documents = []
        
        # Check if corpus directory exists
        if not self.corpus_path.exists():
            print(f"Creating corpus directory: {self.corpus_path}")
            self.corpus_path.mkdir(parents=True, exist_ok=True)
            print("Please add PDF files to the corpus directory")
            return
        
        pdf_files = list(self.corpus_path.glob("*.pdf"))
        if not pdf_files:
            print(f"No PDF files found in {self.corpus_path}")
            # Create dummy document for testing
            documents.append(Document(
                page_content="This is a placeholder document. Add real research papers to the corpus directory.",
                metadata={"source": "placeholder.pdf"}
            ))
        else:
            for pdf_file in pdf_files:
                try:
                    print(f"Processing: {pdf_file.name}")
                    with pdfplumber.open(pdf_file) as pdf:
                        text = ""
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + "\n"
                        
                        if text.strip():
                            documents.append(Document(
                                page_content=text,
                                metadata={
                                    "source": str(pdf_file.name),
                                    "type": "paper"
                                }
                            ))
                except Exception as e:
                    print(f"Error processing {pdf_file}: {e}")
        
        if not documents:
            print("No documents to index")
            return
        
        # Split documents
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        
        split_docs = text_splitter.split_documents(documents)
        print(f"Created {len(split_docs)} chunks from {len(documents)} documents")
        
        # Create vectorstore
        try:
            self.vectorstore = FAISS.from_documents(
                split_docs,
                self.embeddings
            )
            
            # Save index
            self.index_path.mkdir(parents=True, exist_ok=True)
            self.vectorstore.save_local(str(self.index_path))
            print(f"Index saved to {self.index_path}")
        except Exception as e:
            print(f"Error creating vectorstore: {e}")
            raise
        
    def load_index(self):
        """Load existing FAISS index"""
        if self.index_path.exists() and (self.index_path / "index.faiss").exists():
            try:
                print(f"Loading existing index from {self.index_path}")
                self.vectorstore = FAISS.load_local(
                    str(self.index_path),
                    self.embeddings,
                    allow_dangerous_deserialization=True
                )
                print("Index loaded successfully")
            except Exception as e:
                print(f"Error loading index: {e}")
                print("Rebuilding index...")
                self.build_index()
        else:
            print("No existing index found, building new index...")
            self.build_index()
    
    def retrieve(self, query: str, k: int = 10) -> List[Dict[str, Any]]:
        """Retrieve top-k relevant documents"""
        if not self.vectorstore:
            self.load_index()
        
        if not self.vectorstore:
            print("No vectorstore available")
            return []
        
        try:
            # Use similarity search with relevance scores
            docs_and_scores = self.vectorstore.similarity_search_with_score(query, k=k)
            
            results = []
            for doc, score in docs_and_scores:
                results.append({
                    "content": doc.page_content,
                    "source": doc.metadata.get("source", "unknown"),
                    "score": float(score),
                    "metadata": doc.metadata
                })
            
            return results
        except Exception as e:
            print(f"Error during retrieval: {e}")
            return []


def retriever_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """LangGraph node for retrieval"""
    topic = state.get("topic", "")
    corpus_path = os.getenv("CORPUS_PATH", "./corpus")
    index_path = os.getenv("VECTOR_DB_PATH", "./vector_index")
    
    print(f"\n=== RETRIEVER NODE ===")
    print(f"Topic: {topic}")
    
    try:
        retriever = CorpusRetriever(corpus_path, index_path)
        
        # Retrieve relevant documents
        docs = retriever.retrieve(topic, k=20)
        
        print(f"Retrieved {len(docs)} documents")
        
        return {
            "retrieved_docs": docs,
            "messages": [f"Retrieved {len(docs)} documents for topic: {topic}"]
        }
    except Exception as e:
        print(f"Error in retriever node: {e}")
        return {
            "retrieved_docs": [],
            "messages": [f"Error in retrieval: {str(e)}"]
        }
