# OcodeAssignment

A small FastAPI project implementing a Retrieval-Augmented Generation (RAG) flow: upload documents, index them into a vector store, and ask questions that are answered by an LLM using retrieved context.

## What this repo does

- Accepts document uploads (PDF, TXT, MD, DOCX).
- Splits documents into chunks and generates embeddings stored in a Chroma collection.
- Uses a retrieval tool to fetch relevant document chunks for user queries.
- Calls a Groq-backed/chat LLM (configured in `app.services.generation`) and provides retrieved context as tools to the model.
- If the system cannot find an answer in the documents, it returns the explicit fallback phrase: "I don't know about this" (no hallucination).

## Files of interest

- `app/main.py` — FastAPI app entrypoint.
- `app/api/routes.py` — HTTP endpoints for uploading documents and querying chat.
- `app/services/ingestion.py` — Document loading, chunking, and indexing logic (supports PDF, TXT, MD, DOCX).
- `app/services/retrieval.py` — Retrieval tool used by the generation service.
- `app/services/generation.py` — LLM invocation and tool orchestration (fallback logic lives here).
- `app/services/vector_store.py` — Chroma vector store wrapper.
- `requirements.txt` — Python dependencies (ensure installed).

## RAG flow (high level)

1. Upload: user uploads a document to `/document/upload`.
2. Ingest: `ingestion_service` chooses a loader based on the file type, extracts text, splits into chunks using `RecursiveCharacterTextSplitter`, generates embeddings, and adds them (with metadata) into the Chroma collection.
3. Query: user sends a query to `/chat/query`.
4. Retrieve: the generation service calls the `retrieve_documents` tool which queries the vector store for the most relevant chunks.
5. Generate: the LLM is called with a system prompt instructing to use retrieved documents; if no relevant content exists, the model is guided to reply exactly: "I don't know about this".

This RAG pipeline reduces hallucination by constraining the model to rely on retrieved document content and providing a clear fallback when no evidence exists.

## Prerequisites

- Python 3.12 (the Dockerfile uses python:3.12-slim)
- pip
- Optional: Docker (for containerized runs)

You should also set the following environment variables (examples in `.env` or system env):

- `GROQ_API_KEY` — your Groq API key used by `ChatGroq`.
- `EMBEDDING_MODEL_NAME` — the embedding model name used by `HuggingFaceEmbeddings` (configured in `app.core.config`).
- `CHUNK_SIZE` and `CHUNK_OVERLAP` — optional numeric settings for text chunking (default values are read from `app.core.config`).

## Setup (local, PowerShell)

1. Create and activate a virtual environment (optional but recommended):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
python -m pip install --upgrade pip; pip install -r .\requirements.txt
```

3. Configure environment variables. Create a `.env` in repo root or export them in your shell. Example `.env`:

```
GROQ_API_KEY=your_groq_api_key_here
EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
```

4. Run the app (development mode):

```powershell
# Run with reload for development
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
# Or run directly as a module
python -m app.main
```

The API should be available at `http://127.0.0.1:8000` and the automatic docs at `http://127.0.0.1:8000/docs`.

## API usage examples (PowerShell / curl)

Upload a document (multipart/form-data):

```powershell
curl -F "file=@C:\path\to\document.docx" http://127.0.0.1:8000/document/upload
```

Successful response:

```json
{
  "chunks_processed": 12,
  "message": "Document ingested successfully"
}
```

Ask a question:

```powershell
curl -X POST -H "Content-Type: application/json" -d '{"query":"What is the main topic of the document?"}' http://127.0.0.1:8000/chat/query
```

Possible responses:
- If answer found: {"answer":"...answer with optional citations..."}
- If nothing relevant: {"answer":"I don't know about this"}

## Docker

Build and run the container (from repo root):

```powershell
docker build -t ocode-assignment:latest .
docker run -p 8000:8000 --rm --env GROQ_API_KEY="your_key_here" ocode-assignment:latest
```

Notes:
- If native libraries are required by dependencies (for example certain vector DB backends), you may need to add apt packages to the `Dockerfile`.
- For production, consider adding a non-root user, pinning deps, and multi-stage builds.

## Supported document types

- PDF (`.pdf`) — parsed with `PyPDFLoader`.
- Plain text / Markdown (`.txt`, `.md`) — parsed with `TextLoader`.
- DOCX (`.docx`) — parsed using `python-docx` to extract paragraph text.

If you try to upload an unsupported extension, the server will respond with an HTTP 500/400 and message: `Unsupported file type: .ext`.

Limitations:
- Legacy `.doc` (binary Word) is not supported. If you need `.doc` conversion we can add LibreOffice-based conversion or require users to save as `.docx`.

## Behavior when no answer is found

- The generation layer instructs the model to explicitly reply with: "I don't know about this" when the retrieval returns no useful documents. The service also contains fallbacks that return the same phrase if tool results or model output are empty.

This prevents the model from hallucinating facts not present in your documents.

## Troubleshooting

- "Import 'docx' could not be resolved": make sure `python-docx` is installed (it is included in `requirements.txt`). Run:

```powershell
pip install python-docx
```

- Groq / LLM errors: ensure `GROQ_API_KEY` is set and valid.

- Chroma / embeddings errors: ensure the embedding model name is correct and any model files are available in your environment.

- If uploads fail with large files, check server memory and file size limits for FastAPI / the server.

## Testing ideas

- Unit test ingestion of each supported file type and that `chunks_processed` matches expectations.
- Test retrieval returns no results for unrelated queries and ensure `"I don't know about this"` is returned by the `/chat/query` endpoint.

## Next steps / improvements

- Add `.doc` (legacy Word) conversion if you need to support older documents.
- Add structured citations in responses (e.g., include source filenames and chunk IDs).
- Add logging/metrics for retrieval hits/misses and response times.
- Add a `docker-compose.yml` if you need external services locally (e.g., Redis, a DB, or a vector store service).

---

If you'd like, I can also add a `CONTRIBUTING.md` and a minimal test suite to confirm ingestion and the fallback behavior. Which of those would you prefer next?