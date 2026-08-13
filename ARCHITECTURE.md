# Production-Grade RAG Architecture Flow

This document outlines the end-to-end flow of the Enterprise RAG System, featuring Query Routing, Hybrid Search, Reranking, and Telemetry.

## Architecture Diagram

```mermaid
graph TD
    %% User Inputs
    User((User)) -->|Sends Chat Message| Frontend[Frontend UI]
    Frontend -->|POST /api/chat| Router{LLM Query Router}

    %% Routing Logic
    Router -->|Intent: Structured Data| Text2SQL[Text-to-SQL Agent]
    Router -->|Intent: Unstructured Data| HybridSearch[Qdrant Hybrid Search]
    Router -->|Intent: Conversational| General[LLM General Greeting]

    %% Structured Pipeline (PostgreSQL)
    Text2SQL -->|Generates SQL| Postgres[(PostgreSQL DB)]
    Postgres -->|Returns Rows| SQLAnswer[LLM Formats DB Results]
    
    %% Unstructured Pipeline (Qdrant)
    HybridSearch -->|Dense Vector| NomicEmbed(Nomic Dense Embeddings)
    HybridSearch -->|Sparse Vector| BM25(BM25 Sparse Embeddings)
    NomicEmbed & BM25 --> QdrantDB[(Qdrant Vector DB)]
    QdrantDB -->|Returns Top 10 Chunks| Reranker{Flashrank Reranker}
    Reranker -->|Re-scores & Selects Top 3| RAGAnswer[LLM Contextual Answer]

    %% Telemetry & Response
    SQLAnswer & RAGAnswer --> TrustScore[Calculate Trust Score]
    TrustScore --> Telemetry[(PostgreSQL Telemetry DB)]
    General --> Telemetry
    TrustScore -->|Returns Answer + Score| Frontend
    General -->|Returns Answer (No Score)| Frontend

    %% Background Evaluation
    Telemetry -.->|Async Trigger| Evaluator{LLM Self-Evaluator}
    Evaluator -.->|Update Eval Score| Telemetry
```

---

## 1. Query Routing (Agentic Decision Engine)
When a user asks a question, it is first sent to an LLM-powered **Query Router**. The router evaluates the semantic intent of the question.
- If it's a simple greeting ("hi") or capabilities question ("what can you do"), it routes to the **General Conversation Pipeline** (bypassing the databases entirely).
- If the question asks about explicit contractual details (e.g., *"What is the end date of the Acme Corp contract?"*), it routes the query to the **Structured Pipeline**.
- If the question asks about knowledge found in uploaded PDFs, it routes the query to the **Unstructured Pipeline**.

## 2. Structured Pipeline (Text-to-SQL)
For contract-related queries:
1. The LLM converts the natural language question into a strict SQL query.
2. The query is executed safely against the **PostgreSQL Database**.
3. The raw rows are returned to the LLM, which formats them into a conversational answer.

## 3. Unstructured Pipeline (Hybrid Search + Reranking)
For document-related queries, the system uses a state-of-the-art multi-stage retrieval architecture:
1. **Hybrid Retrieval:** The question is converted into two formats:
   - **Dense Vectors** (Nomic Embeddings) to catch semantic meaning and synonyms.
   - **Sparse Vectors** (BM25) to catch exact keyword matches (vital for names, acronyms, and specific part numbers).
2. Qdrant returns the Top 10 results blending both methods.
3. **Cross-Encoder Reranking:** A secondary, highly accurate ML model (Flashrank) reads the question and all 10 retrieved chunks. It scores them based on true relevance and re-orders the list, selecting only the absolute Top 3 for the LLM.

## 4. Telemetry, Observability & Trust Scoring
- **Trust Score:** Every AI reply sent to the frontend includes a "Trust Score" (calculated by combining the reranker's confidence and the LLM's certainty). Conversational greetings hide this badge for UX purposes.
- **Observability:** Every interaction (the exact prompt, latency, the chosen route, retrieved chunks, and the final answer) is logged into the `chat_logs` table in PostgreSQL.
- **Continuous Evaluation:** In the background, the LLM asynchronously reviews its own answers against the retrieved context to grade itself on "Faithfulness" and "Relevance". Admins can view these grades in the Admin Dashboard to monitor the health of the system.
