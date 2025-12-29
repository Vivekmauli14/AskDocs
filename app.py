"""
AskDocs - Production-Ready RAG System for Documentation
Allows SMEs to provide their documentation and ask questions about it.
"""
import json
import requests
from flask import Flask, request, jsonify, session
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import time
import logging
from datetime import datetime, timedelta
import uuid
import hashlib
from typing import List, Dict, Optional

# Import our modules
import config
from database import (
    init_db, get_db, Website, Document, DocumentChunk, 
    ChatSession, ChatMessage, SessionLocal
)
from vector_store import vector_store
from chunking import chunk_document
from scraper import scrape_with_timeout

# --- Setup Logging ---
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format=config.LOG_FORMAT
)
logger = logging.getLogger(__name__)

# --- Initialize Database ---
try:
    init_db()
    logger.info("Database initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize database: {e}")

# --- Flask App Setup ---
app = Flask(__name__)
app.secret_key = config.DATABASE_URL  # Use DB URL as secret key (change in production)
app.config['MAX_CONTENT_LENGTH'] = config.MAX_CONTENT_LENGTH
CORS(app, supports_credentials=True)

# --- Rate Limiting ---
if config.RATE_LIMIT_ENABLED:
    limiter = Limiter(
        app=app,
        key_func=get_remote_address,
        default_limits=["100 per hour"],
        storage_uri="memory://"
    )
    logger.info("Rate limiting enabled")
else:
    limiter = None

# --- Session Management ---
def get_or_create_session() -> str:
    """Get existing session ID or create a new one."""
    if 'session_id' not in session:
        session['session_id'] = str(uuid.uuid4())
        
        # Create database session
        db = SessionLocal()
        try:
            chat_session = ChatSession(
                session_id=session['session_id'],
                created_at=datetime.utcnow(),
                last_active=datetime.utcnow()
            )
            db.add(chat_session)
            db.commit()
        except Exception as e:
            logger.error(f"Error creating chat session: {e}")
            db.rollback()
        finally:
            db.close()
    
    return session['session_id']

def update_session_activity(session_id: str):
    """Update last activity timestamp."""
    db = SessionLocal()
    try:
        chat_session = db.query(ChatSession).filter_by(session_id=session_id).first()
        if chat_session:
            chat_session.last_active = datetime.utcnow()
            db.commit()
    except Exception as e:
        logger.error(f"Error updating session: {e}")
        db.rollback()
    finally:
        db.close()

def get_conversation_history(session_id: str, limit: int = 5) -> List[Dict]:
    """Get recent conversation history for context."""
    db = SessionLocal()
    try:
        chat_session = db.query(ChatSession).filter_by(session_id=session_id).first()
        if not chat_session:
            return []
        
        messages = db.query(ChatMessage)\
            .filter_by(session_id=chat_session.id)\
            .order_by(ChatMessage.created_at.desc())\
            .limit(limit * 2)\
            .all()
        
        # Reverse to chronological order
        messages = list(reversed(messages))
        
        return [
            {
                'role': msg.role,
                'content': msg.content
            }
            for msg in messages
        ]
    finally:
        db.close()

def save_message(session_id: str, role: str, content: str, sources: List[str] = None):
    """Save a message to the database."""
    db = SessionLocal()
    try:
        chat_session = db.query(ChatSession).filter_by(session_id=session_id).first()
        if not chat_session:
            logger.warning(f"Session not found: {session_id}")
            return
        
        message = ChatMessage(
            session_id=chat_session.id,
            role=role,
            content=content,
            sources=json.dumps(sources) if sources else None,
            created_at=datetime.utcnow()
        )
        db.add(message)
        db.commit()
    except Exception as e:
        logger.error(f"Error saving message: {e}")
        db.rollback()
    finally:
        db.close()

# --- Scraping Logic ---
def process_and_store_documents(url: str, documents: List[Dict]) -> tuple:
    """Process scraped documents and store in database and vector store."""
    db = SessionLocal()
    try:
        # Create or get website record
        website = db.query(Website).filter_by(url=url).first()
        if website:
            # Clear existing data
            logger.info(f"Clearing existing data for {url}")
            vector_store.delete_website(url)
            db.query(Document).filter_by(website_id=website.id).delete()
            db.commit()
        else:
            website = Website(url=url, scraped_at=datetime.utcnow())
            db.add(website)
            db.commit()
        
        total_chunks = 0
        
        # Process each document
        for doc_data in documents:
            # Create document record
            document = Document(
                website_id=website.id,
                url=doc_data['url'],
                title=doc_data['title'],
                content=doc_data['content'],
                content_hash=doc_data['content_hash'],
                created_at=datetime.utcnow()
            )
            db.add(document)
            db.flush()  # Get the document ID
            
            # Chunk the content
            chunks = chunk_document(
                doc_data['content'],
                metadata={
                    'source_url': doc_data['url'],
                    'title': doc_data['title'],
                    'website_url': url
                }
            )
            
            # Add to vector store
            embedding_ids = vector_store.add_documents(chunks, url)
            
            # Save chunk records
            for i, (chunk, embedding_id) in enumerate(zip(chunks, embedding_ids)):
                chunk_record = DocumentChunk(
                    document_id=document.id,
                    chunk_text=chunk['text'],
                    chunk_index=i,
                    embedding_id=embedding_id,
                    created_at=datetime.utcnow()
                )
                db.add(chunk_record)
            
            total_chunks += len(chunks)
        
        # Update website stats
        website.page_count = len(documents)
        website.scraped_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"Processed {len(documents)} documents with {total_chunks} chunks")
        return True, f"Successfully scraped {len(documents)} pages and created {total_chunks} chunks."
        
    except Exception as e:
        logger.error(f"Error processing documents: {e}")
        db.rollback()
        return False, f"Error processing documents: {str(e)}"
    finally:
        db.close()

# --- Answer Generation ---
def generate_answer_with_ollama(query: str, context: List[Dict], conversation_history: List[Dict] = None) -> tuple:
    """
    Generate answer using Ollama with conversation context.
    
    Returns:
        (answer, sources)
    """
    system_prompt = (
        "You are a helpful assistant for answering questions about documentation. "
        "Use ONLY the provided context to answer the user's question. "
        "If the answer is not found in the context, say 'I could not find an answer in the provided documentation.' "
        "Be concise and accurate. If you reference specific information, indicate which source it came from."
    )
    
    # Format context with sources
    context_parts = []
    sources = []
    for i, ctx in enumerate(context, 1):
        source_url = ctx['metadata'].get('source_url', 'Unknown')
        context_parts.append(f"[Source {i}: {source_url}]\n{ctx['text']}")
        sources.append({
            'url': source_url,
            'title': ctx['metadata'].get('title', ''),
            'score': ctx.get('score', 0)
        })
    
    context_str = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant context found."
    
    # Build conversation context
    conversation_context = ""
    if conversation_history and len(conversation_history) > 0:
        conv_parts = []
        for msg in conversation_history[-4:]:  # Last 2 exchanges
            role = "User" if msg['role'] == 'user' else "Assistant"
            conv_parts.append(f"{role}: {msg['content']}")
        conversation_context = "\n".join(conv_parts)
    
    # Format full prompt
    full_prompt = f"""
Context from documentation:
---
{context_str}
---

{f"Previous conversation:" if conversation_context else ""}
{conversation_context}

Current question:
{query}

Answer:"""

    payload = {
        "model": config.OLLAMA_MODEL,
        "system": system_prompt,
        "prompt": full_prompt,
        "stream": False
    }

    try:
        max_retries = 3
        delay = 2
        
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    config.OLLAMA_URL, 
                    json=payload, 
                    headers={'Content-Type': 'application/json'}, 
                    timeout=config.OLLAMA_TIMEOUT
                )
                response.raise_for_status()
                
                result = response.json()
                answer = result.get('response', '').strip()
                
                if answer:
                    return answer, sources
                else:
                    logger.warning(f"Empty response from Ollama: {result}")
                    return "Sorry, I received an empty response from the AI model.", []
                    
            except requests.exceptions.ConnectionError as e:
                logger.error(f"Ollama connection error: {e}")
                if attempt + 1 == max_retries:
                    return f"Error: Could not connect to Ollama at {config.OLLAMA_URL}. Please ensure Ollama is running.", []
                time.sleep(delay)
                delay *= 2
            
            except requests.exceptions.RequestException as e:
                logger.error(f"Ollama request failed (attempt {attempt + 1}): {e}")
                if attempt + 1 == max_retries:
                    return f"Error: Failed to get response from Ollama model '{config.OLLAMA_MODEL}'.", []
                time.sleep(delay)
                delay *= 2
            
    except Exception as e:
        logger.error(f"Error calling Ollama: {e}")
        return f"Sorry, an error occurred while generating the answer: {str(e)}", []

# --- API Endpoints ---

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring."""
    db = SessionLocal()
    try:
        # Check database
        db.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = f"unhealthy: {str(e)}"
    finally:
        db.close()
    
    # Check vector store
    try:
        stats = vector_store.get_stats()
        vector_status = "healthy"
    except Exception as e:
        logger.error(f"Vector store health check failed: {e}")
        vector_status = f"unhealthy: {str(e)}"
        stats = {}
    
    return jsonify({
        "status": "healthy" if db_status == "healthy" and vector_status == "healthy" else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "components": {
            "database": db_status,
            "vector_store": vector_status
        },
        "stats": stats
    })

@app.route('/scrape', methods=['POST'])
def handle_scrape():
    """
    API endpoint to trigger the scraper.
    Expects JSON: { "url": "https://...", "recursive": true }
    """
    # Apply rate limiting if enabled
    if limiter:
        limiter.limit(config.RATE_LIMIT_SCRAPE)(lambda: None)()
    
    data = request.json
    url = data.get('url')
    recursive = data.get('recursive', True)
    
    if not url:
        return jsonify({"error": "URL is required."}), 400
    
    logger.info(f"Scraping requested for: {url} (recursive={recursive})")
    
    try:
        # Scrape the website
        documents = scrape_with_timeout(url, recursive=recursive)
        
        if not documents:
            return jsonify({"error": "No content could be extracted from the website."}), 400
        
        # Process and store
        success, message = process_and_store_documents(url, documents)
        
        if success:
            return jsonify({
                "message": message,
                "pages_scraped": len(documents)
            })
        else:
            return jsonify({"error": message}), 500
            
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Scraping error: {e}")
        return jsonify({"error": f"An error occurred while scraping: {str(e)}"}), 500

@app.route('/chat', methods=['POST'])
def handle_chat():
    """
    API endpoint to handle a user's chat message.
    Expects JSON: { "query": "..." }
    """
    # Apply rate limiting if enabled
    if limiter:
        limiter.limit(config.RATE_LIMIT_CHAT)(lambda: None)()
    
    data = request.json
    query = data.get('query')
    
    if not query:
        return jsonify({"error": "Query is required."}), 400
    
    # Get or create session
    session_id = get_or_create_session()
    update_session_activity(session_id)
    
    logger.info(f"Chat query from session {session_id}: {query}")
    
    # Check if we have any data
    stats = vector_store.get_stats()
    if stats['total_chunks'] == 0:
        answer = "I have no documentation to read. Please scrape a website first."
        save_message(session_id, 'user', query)
        save_message(session_id, 'assistant', answer)
        return jsonify({"answer": answer, "sources": []})
    
    try:
        # Get conversation history
        history = get_conversation_history(session_id)
        
        # Retrieve relevant context from vector store
        logger.info(f"Searching for context: {query}")
        context_results = vector_store.search(query, top_k=config.TOP_K_RESULTS)
        logger.info(f"Found {len(context_results)} relevant chunks")
        
        # Generate answer
        answer, sources = generate_answer_with_ollama(query, context_results, history)
        
        # Save messages
        save_message(session_id, 'user', query)
        save_message(session_id, 'assistant', answer, [s['url'] for s in sources])
        
        return jsonify({
            "answer": answer,
            "sources": sources,
            "session_id": session_id
        })
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

@app.route('/history', methods=['GET'])
def get_history():
    """Get conversation history for current session."""
    session_id = session.get('session_id')
    if not session_id:
        return jsonify({"messages": []})
    
    try:
        history = get_conversation_history(session_id, limit=20)
        return jsonify({"messages": history})
    except Exception as e:
        logger.error(f"Error fetching history: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/clear', methods=['POST'])
def clear_session():
    """Clear current session history."""
    session_id = session.get('session_id')
    if session_id:
        db = SessionLocal()
        try:
            chat_session = db.query(ChatSession).filter_by(session_id=session_id).first()
            if chat_session:
                db.query(ChatMessage).filter_by(session_id=chat_session.id).delete()
                db.commit()
                logger.info(f"Cleared session: {session_id}")
        except Exception as e:
            logger.error(f"Error clearing session: {e}")
            db.rollback()
        finally:
            db.close()
    
    return jsonify({"message": "Session cleared"})

@app.route('/stats', methods=['GET'])
def get_stats():
    """Get system statistics."""
    db = SessionLocal()
    try:
        websites = db.query(Website).count()
        documents = db.query(Document).count()
        chunks = db.query(DocumentChunk).count()
        sessions = db.query(ChatSession).count()
        messages = db.query(ChatMessage).count()
        
        vector_stats = vector_store.get_stats()
        
        return jsonify({
            "websites_scraped": websites,
            "documents": documents,
            "chunks": chunks,
            "chat_sessions": sessions,
            "messages": messages,
            "vector_store": vector_stats
        })
    finally:
        db.close()

if __name__ == '__main__':
    logger.info(f"Starting AskDocs server")
    logger.info(f"Ollama URL: {config.OLLAMA_URL}")
    logger.info(f"Ollama Model: {config.OLLAMA_MODEL}")
    logger.info(f"Database: {config.DATABASE_URL}")
    logger.info(f"Vector DB: {config.VECTOR_DB_PATH}")
    logger.info("Available endpoints:")
    logger.info("  GET  /health - Health check")
    logger.info("  POST /scrape - Scrape documentation")
    logger.info("  POST /chat - Ask questions")
    logger.info("  GET  /history - Get chat history")
    logger.info("  POST /clear - Clear session")
    logger.info("  GET  /stats - Get statistics")
    
    # For local development
    app.run(debug=config.DEBUG, port=5000, host='0.0.0.0')
