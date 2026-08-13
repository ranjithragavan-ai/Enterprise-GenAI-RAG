# Enterprise GenAI RAG

Enterprise GenAI RAG is a production-grade Retrieval-Augmented Generation (RAG) pipeline built for high-security enterprise environments. It seamlessly bridges the gap between unstructured knowledge (PDFs) and structured business data (SQL databases) while ensuring complete privacy through local LLMs.

## 🌟 Key Features

* **Agentic Query Routing:** Dynamically routes user intent to either a Text-to-SQL agent, an unstructured Vector DB search, or a general conversational agent.
* **Hybrid Search & Reranking:** Leverages Qdrant for BM25 (Sparse) + Nomic (Dense) hybrid retrieval, piped through a Flashrank cross-encoder for unparalleled context precision.
* **Zero-Latency Semantic Caching:** Instantly resolves repeated or semantically similar queries without hitting the LLM generation loop.
* **LLM-as-a-Judge Guardrails:** Robust input/output firewalling that intercepts prompt injections (e.g., "ignore all instructions") and filters toxic outputs.
* **Role-Based Access Control (RBAC):** Document-level metadata isolation ensures users can only retrieve vectors from documents they are authorized to access.
* **Streaming Tokens:** Real-time generation streaming to the UI via Server-Sent Events (SSE).
* **Enterprise Telemetry:** 100% of pipeline traces—including LLM prompts, hybrid chunk scores, SQL queries, and async self-evaluations (Faithfulness/Relevance)—are logged to PostgreSQL.

## 🏗️ Architecture

1. **Frontend:** Vanilla JS/HTML/CSS with a sleek, responsive dark-mode UI.
2. **Backend:** FastAPI (Python).
3. **LLM Engine:** Ollama (gemma4:12b for generation, nomic-embed-text for embeddings).
4. **Vector Store:** Qdrant (Docker).
5. **Relational Database:** PostgreSQL (Structured Contracts + Telemetry Logs).

For a detailed breakdown of the internal workflows, please review the [Architecture Documentation](ARCHITECTURE.md).

## 🚀 Quickstart

### Prerequisites
* Python 3.10+
* Docker (for Qdrant & PostgreSQL)
* Ollama installed locally

### Setup Instructions

1. **Start Infrastructure Services**
   `ash
   # Start Qdrant
   docker run -p 6333:6333 -p 6334:6334 -v qdrant_storage:/qdrant/storage:z qdrant/qdrant
   
   # Start PostgreSQL
   docker run --name rag-postgres -e POSTGRES_USER=admin -e POSTGRES_PASSWORD=password123 -e POSTGRES_DB=rag_telemetry -p 5432:5432 -d postgres
   `

2. **Pull Local Models**
   `ash
   ollama pull gemma4:12b
   ollama pull nomic-embed-text
   `

3. **Install Dependencies**
   `ash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows use: .\venv\Scripts\activate
   pip install -r requirements.txt
   `

4. **Initialize the Database**
   `ash
   python create_db.py
   python seed_db.py
   `

5. **Run the Application**
   `ash
   uvicorn main:app --port 3000 --reload
   `

6. **Access the UI**
   Open frontend/index.html in your web browser.

## 🛡️ Security & Privacy
Because Enterprise GenAI RAG runs completely locally via Ollama, **no data ever leaves your network**. Coupled with the integrated Prompt Guardrails and strict RBAC filtering during Qdrant queries, this system is heavily hardened against data leakage and injection attacks.

## 📜 License
This project is licensed under the MIT License - see the LICENSE file for details.
