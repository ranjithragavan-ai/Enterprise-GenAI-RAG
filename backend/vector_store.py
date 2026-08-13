import os
from qdrant_client import QdrantClient
from qdrant_client.http import models
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_qdrant import QdrantVectorStore, FastEmbedSparse, RetrievalMode
from langchain_community.document_compressors.flashrank_rerank import FlashrankRerank
from langchain_classic.retrievers import ContextualCompressionRetriever
from dotenv import load_dotenv

load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION_NAME = "knowledge_base_v2" # V2 for hybrid search schema

# Initialize Qdrant Client
client = QdrantClient(url=QDRANT_URL)

# Initialize Embeddings (Dense & Sparse)
embeddings = OllamaEmbeddings(model="nomic-embed-text:latest")
sparse_embeddings = FastEmbedSparse(model_name="Qdrant/bm25")

_collection_ensured = False

def ensure_collection_exists():
    """Lazily ensure the Qdrant collection exists with sparse and dense support."""
    global _collection_ensured
    if _collection_ensured:
        return True
    try:
        client.get_collection(collection_name=COLLECTION_NAME)
        _collection_ensured = True
        return True
    except Exception:
        try:
            print(f"Creating collection {COLLECTION_NAME} for Hybrid Search")
            client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=models.VectorParams(
                    size=768, 
                    distance=models.Distance.COSINE
                ),
                sparse_vectors_config={
                    "sparse": models.SparseVectorParams(
                        modifier=models.Modifier.IDF
                    )
                }
            )
            print(f"Creating collection query_cache for Semantic Caching")
            client.create_collection(
                collection_name="query_cache",
                vectors_config=models.VectorParams(
                    size=768, 
                    distance=models.Distance.COSINE
                )
            )
            _collection_ensured = True
            return True
        except Exception as e:
            print(f"Warning: Could not connect to Qdrant at {QDRANT_URL}: {e}")
            return False

def check_semantic_cache(query: str, threshold: float = 0.95) -> str:
    if not ensure_collection_exists(): return None
    try:
        query_vector = embeddings.embed_query(query)
        results = client.query_points(
            collection_name="query_cache",
            query=query_vector,
            limit=1
        )
        if results and results.points and results.points[0].score >= threshold:
            print(f"\n--- [LOG] Semantic Cache HIT! Score: {results.points[0].score:.3f} ---")
            return results.points[0].payload.get("answer")
    except Exception as e:
        print(f"Cache check error: {e}")
    return None

def set_semantic_cache(query: str, answer: str):
    if not ensure_collection_exists(): return
    try:
        query_vector = embeddings.embed_query(query)
        # Using hash of query as ID to prevent duplicates of exact matches
        point_id = hash(query) & ((1<<63)-1) # ensure positive 64bit integer for qdrant
        client.upsert(
            collection_name="query_cache",
            points=[
                models.PointStruct(
                    id=point_id,
                    vector=query_vector,
                    payload={"query": query, "answer": answer}
                )
            ]
        )
    except Exception as e:
        print(f"Cache set error: {e}")

ensure_collection_exists()

def process_and_store_pdf(file_path: str, filename: str, owner: str = "system"):
    if not ensure_collection_exists():
        return False
    
    try:
        loader = PyMuPDFLoader(file_path)
        docs = loader.load()
        
        for doc in docs:
            doc.metadata['filename'] = filename
            doc.metadata['owner'] = owner
            
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
        chunks = text_splitter.split_documents(docs)
        
        qdrant = QdrantVectorStore(
            client=client, 
            collection_name=COLLECTION_NAME, 
            embedding=embeddings,
            sparse_embedding=sparse_embeddings,
            retrieval_mode=RetrievalMode.HYBRID,
            vector_name="",
            sparse_vector_name="sparse"
        )
        
        qdrant.add_documents(chunks)
        print(f"Successfully processed and stored {filename} for owner {owner}")
        return True
    except Exception as e:
        print(f"Error processing {filename}: {e}")
        return False

def query_knowledge_base(question: str, user_role: str, username: str, top_k: int = 5) -> tuple[str, float, dict]:
    """
    Queries Qdrant using Hybrid Search, reranks with Flashrank, and returns (context_str, max_score, trace_dict).
    Enforces RBAC by filtering on the 'owner' metadata field.
    """
    trace_log = {
        "hybrid_search_results": [],
        "reranker_results": []
    }
    
    if not ensure_collection_exists():
        return "", 0.0, trace_log
    
    try:
        qdrant = QdrantVectorStore(
            client=client,
            collection_name=COLLECTION_NAME,
            embedding=embeddings,
            sparse_embedding=sparse_embeddings,
            retrieval_mode=RetrievalMode.HYBRID,
            vector_name="",
            sparse_vector_name="sparse"
        )
        
        # Build RBAC Filter
        filter_kwargs = {}
        if user_role != "admin":
            from qdrant_client.http import models as rest
            rbac_filter = rest.Filter(
                should=[
                    rest.FieldCondition(key="metadata.owner", match=rest.MatchValue(value=username)),
                    rest.FieldCondition(key="metadata.owner", match=rest.MatchValue(value="system"))
                ]
            )
            filter_kwargs["filter"] = rbac_filter
        
        # Hybrid Search Retriever (Top 10 initially)
        retriever = qdrant.as_retriever(search_kwargs={"k": 10, **filter_kwargs})
        
        # Manually invoke base retriever to capture pre-reranker state
        print(f"\n--- [LOG] Qdrant Pipeline: Base Hybrid Search ---")
        initial_docs = retriever.invoke(question)
        
        for doc in initial_docs:
            trace_log["hybrid_search_results"].append({
                "source": doc.metadata.get("filename", "Unknown"),
                "content_snippet": doc.page_content[:150]
            })
            
        # Manually compress/rerank
        compressor = FlashrankRerank(top_n=top_k)
        print(f"--- [LOG] Qdrant Pipeline: Reranking Top {len(initial_docs)} Docs ---")
        
        results = []
        if initial_docs:
            results = compressor.compress_documents(initial_docs, question)
        
        if not results:
            print("--- [LOG] Qdrant Pipeline: No chunks retrieved! ---")
            return "", 0.0, trace_log
        
        context_parts = []
        max_score = 0.0
        
        print(f"--- [LOG] Qdrant Pipeline: Top {len(results)} Chunks Retrieved ---")
        for idx, doc in enumerate(results):
            source = doc.metadata.get('filename', 'Unknown')
            owner = doc.metadata.get('owner', 'Unknown')
            score = doc.metadata.get('relevance_score', 0.0)
            if score > max_score:
                max_score = score
            
            trace_log["reranker_results"].append({
                "source": source,
                "owner": owner,
                "relevance_score": float(score),
                "content_snippet": doc.page_content[:150]
            })
            
            print(f" Chunk {idx+1}: [Score: {score:.2f}] [Source: {source}] [Owner: {owner}]")
            print(f" Content: {doc.page_content[:150]}...\n")
            
            context_parts.append(f"[Source: {source} (Score: {score:.2f})]\n{doc.page_content}")
            
        return "\n\n---\n\n".join(context_parts), float(max_score), trace_log
    except Exception as e:
        print(f"Error querying knowledge base: {e}")
        trace_log["error"] = str(e)
        return "", 0.0, trace_log

def delete_pdf_vectors(filename: str):
    if not ensure_collection_exists():
        return False
    try:
        client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="metadata.filename",
                            match=models.MatchValue(value=filename)
                        )
                    ]
                )
            )
        )
        return True
    except Exception as e:
        print(f"Error deleting vectors for {filename}: {e}")
        return False
