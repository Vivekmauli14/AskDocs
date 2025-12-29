"""
Database models and operations for AskDocs.
"""
import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import config

Base = declarative_base()
engine = create_engine(config.DATABASE_URL, echo=config.DEBUG)
SessionLocal = sessionmaker(bind=engine)

class Website(Base):
    """Stores scraped websites."""
    __tablename__ = "websites"
    
    id = Column(Integer, primary_key=True)
    url = Column(String(2048), unique=True, nullable=False, index=True)
    scraped_at = Column(DateTime, default=datetime.utcnow)
    page_count = Column(Integer, default=0)
    status = Column(String(50), default="active")
    
    documents = relationship("Document", back_populates="website", cascade="all, delete-orphan")
    
class Document(Base):
    """Stores individual documents/pages from a website."""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True)
    website_id = Column(Integer, ForeignKey("websites.id"), nullable=False)
    url = Column(String(2048), nullable=False, index=True)
    title = Column(String(512))
    content = Column(Text)
    content_hash = Column(String(64), index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    website = relationship("Website", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

class DocumentChunk(Base):
    """Stores text chunks for vector search."""
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_text = Column(Text, nullable=False)
    chunk_index = Column(Integer)
    embedding_id = Column(String(256))  # ChromaDB ID
    created_at = Column(DateTime, default=datetime.utcnow)
    
    document = relationship("Document", back_populates="chunks")

class ChatSession(Base):
    """Stores user chat sessions."""
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(String(64), unique=True, nullable=False, index=True)
    website_id = Column(Integer, ForeignKey("websites.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

class ChatMessage(Base):
    """Stores individual chat messages."""
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    sources = Column(Text)  # JSON array of source URLs
    created_at = Column(DateTime, default=datetime.utcnow)
    
    session = relationship("ChatSession", back_populates="messages")

def init_db():
    """Initialize the database."""
    Base.metadata.create_all(engine)
    print("Database initialized successfully.")

def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        return db
    finally:
        pass  # Session will be closed by caller

if __name__ == "__main__":
    init_db()
