
from langchain_core.tools import tool
from app.services.vector_store import vector_store
from app.core.config import settings
from langchain_huggingface import HuggingFaceEmbeddings

class RetrievalService:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(model_name=settings.EMBEDDING_MODEL_NAME)
        self.collection = vector_store.get_collection()

    def query_documents(self, query: str, k: int = 3):
        """
        Search for relevant document chunks based on the query.
        """
        query_embedding = self.embeddings.embed_query(query)
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k
            )
        except Exception as e:
            # Handle empty collection or other errors
            print(f"Error querying collection: {e}")
            return []

        # Parse results into a more usable format
        documents = []
        if results['documents']:
            for i, doc_text in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i] if results['metadatas'] else {}
                documents.append(f"Content: {doc_text}\nSource: {metadata.get('source', 'Unknown')}")
        
        return documents

retrieval_service = RetrievalService()

@tool
def retrieve_documents(query: str):
    """
    Retrieve relevant context from the uploaded documents to answer user questions.
    Use this tool when you need to find information within the provided documents.
    """
    results = retrieval_service.query_documents(query)
    if not results:
        return "No relevant documents found."
    return "\n\n".join(results)
