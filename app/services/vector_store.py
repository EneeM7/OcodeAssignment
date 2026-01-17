
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.core.config import settings
import os

class VectorStore:
    _instance = None
    _client = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VectorStore, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        # Ensure the directory exists
        os.makedirs(settings.CHROMA_PERSIST_DIRECTORY, exist_ok=True)
        self._client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIRECTORY)

    def get_client(self):
        return self._client

    def get_collection(self, name: str = "documents"):
        return self._client.get_or_create_collection(name=name)

vector_store = VectorStore()
