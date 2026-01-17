
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from app.services.vector_store import vector_store
from app.core.config import settings
import os
import shutil
from types import SimpleNamespace
try:
    # optional dependency for .docx support
    from docx import Document as DocxDocument
    _HAS_PYDOCX = True
except Exception:
    _HAS_PYDOCX = False

class IngestionService:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(model_name=settings.EMBEDDING_MODEL_NAME)
        self.vector_store_client = vector_store.get_client()
        self.collection = vector_store.get_collection()

    async def process_document(self, file_path: str, original_filename: str):
        # Determine loader based on extension
        file_ext = os.path.splitext(original_filename)[1].lower()
        loader = None
        documents = None
        if file_ext == ".pdf":
            loader = PyPDFLoader(file_path)
        elif file_ext in [".txt", ".md"]:
            loader = TextLoader(file_path)
        elif file_ext == ".docx":
            if not _HAS_PYDOCX:
                raise ValueError("python-docx is required to process .docx files. Please install python-docx in your environment.")
            # Read the docx file and create a single Document-like object
            doc = DocxDocument(file_path)
            full_text = "\n".join([p.text for p in doc.paragraphs if p.text and p.text.strip()])
            # Create a simple Document-like object expected by the splitter
            documents = [SimpleNamespace(page_content=full_text, metadata={})]
        else:
            raise ValueError(f"Unsupported file type: {file_ext}")

        if loader is not None:
            documents = loader.load()
        
        # Split documents
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
        texts = text_splitter.split_documents(documents)
        
        # Prepare for ChromaDB
        ids = [f"{original_filename}_{i}" for i in range(len(texts))]
        documents_content = [doc.page_content for doc in texts]
        metadatas = [{"source": original_filename, "page": doc.metadata.get("page", 0)} for doc in texts]
        
        # Generate embeddings
        embeddings = self.embeddings.embed_documents(documents_content)
        
        # Add to ChromaDB
        self.collection.add(
            ids=ids,
            documents=documents_content,
            metadatas=metadatas,
            embeddings=embeddings
        )
        
        return {"chunks_processed": len(texts), "message": "Document ingested successfully"}

ingestion_service = IngestionService()
