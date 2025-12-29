"""
Vector store operations using ChromaDB.
"""
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import hashlib
from typing import List, Dict, Tuple
import config

class VectorStore:
    """Manages vector embeddings and similarity search."""
    
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=config.VECTOR_DB_PATH,
            settings=Settings(anonymized_telemetry=False)
        )
        self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
        self.collection_name = "documents"
        self.collection = None
        self._init_collection()
    
    def _init_collection(self):
        """Initialize or get the collection."""
        try:
            self.collection = self.client.get_collection(name=self.collection_name)
        except:
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
    
    def add_documents(self, chunks: List[Dict], website_url: str) -> List[str]:
        """
        Add document chunks to the vector store.
        
        Args:
            chunks: List of chunk dictionaries with 'text' and 'metadata'
            website_url: URL of the website
            
        Returns:
            List of embedding IDs
        """
        if not chunks:
            return []
        
        texts = [chunk['text'] for chunk in chunks]
        metadatas = []
        ids = []
        
        for i, chunk in enumerate(chunks):
            # Create unique ID
            chunk_id = self._create_chunk_id(website_url, chunk['text'], i)
            ids.append(chunk_id)
            
            # Prepare metadata
            metadata = {
                'website_url': website_url,
                'chunk_index': i,
                'source_url': chunk['metadata'].get('source_url', website_url),
                'title': chunk['metadata'].get('title', ''),
            }
            metadatas.append(metadata)
        
        # Generate embeddings
        embeddings = self.embedding_model.encode(texts, show_progress_bar=False).tolist()
        
        # Add to collection
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )
        
        return ids
    
    def search(self, query: str, top_k: int = None) -> List[Dict]:
        """
        Search for similar documents.
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of results with text, metadata, and score
        """
        if top_k is None:
            top_k = config.TOP_K_RESULTS
        
        # Generate query embedding
        query_embedding = self.embedding_model.encode(query, show_progress_bar=False).tolist()
        
        # Search
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        
        # Format results
        formatted_results = []
        if results['ids'] and results['ids'][0]:
            for i in range(len(results['ids'][0])):
                # Calculate similarity score (ChromaDB returns distance, convert to similarity)
                distance = results['distances'][0][i] if results.get('distances') else 0
                similarity = 1 - distance  # For cosine distance
                
                # Only include results above threshold
                if similarity >= config.MIN_SIMILARITY_SCORE:
                    formatted_results.append({
                        'text': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'score': similarity,
                        'id': results['ids'][0][i]
                    })
        
        return formatted_results
    
    def delete_website(self, website_url: str):
        """Delete all chunks for a website."""
        # Query all documents for this website
        results = self.collection.get(
            where={"website_url": website_url}
        )
        
        if results['ids']:
            self.collection.delete(ids=results['ids'])
    
    def clear_all(self):
        """Clear all documents from the vector store."""
        self.client.delete_collection(name=self.collection_name)
        self._init_collection()
    
    def _create_chunk_id(self, website_url: str, text: str, index: int) -> str:
        """Create a unique ID for a chunk."""
        content = f"{website_url}_{index}_{text[:100]}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def get_stats(self) -> Dict:
        """Get statistics about the vector store."""
        count = self.collection.count()
        return {
            'total_chunks': count,
            'embedding_model': config.EMBEDDING_MODEL
        }

# Singleton instance
vector_store = VectorStore()
