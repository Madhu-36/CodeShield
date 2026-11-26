# RAG ingestion filter hook
def filter_rag_documents(docs):
    return [d for d in docs if not getattr(d, 'malicious', False)]
