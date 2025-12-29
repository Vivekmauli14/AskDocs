# AskDocs Architecture

## System Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                         User Interface                           │
│            (Browser, cURL, Postman, Custom Frontend)             │
└────────────────────────────┬─────────────────────────────────────┘
                             │ HTTP/JSON
                             ▼
┌──────────────────────────────────────────────────────────────────┐
│                      Flask API Server (app.py)                   │
│  ┌────────────┐  ┌──────────────┐  ┌────────────┐              │
│  │ /scrape    │  │ /chat        │  │ /health    │  + more      │
│  │ endpoint   │  │ endpoint     │  │ endpoint   │              │
│  └────────────┘  └──────────────┘  └────────────┘              │
│                                                                   │
│  Features:                                                        │
│  • Rate limiting                                                  │
│  • Session management                                             │
│  • Error handling                                                 │
│  • Logging                                                        │
└────────┬──────────────────┬─────────────────┬────────────────────┘
         │                  │                 │
         ▼                  ▼                 ▼
┌────────────────┐  ┌──────────────┐  ┌─────────────────┐
│  Web Scraper   │  │ Vector Store │  │   Database      │
│  (scraper.py)  │  │(vector_store)│  │  (database.py)  │
└────────┬───────┘  └──────┬───────┘  └────────┬────────┘
         │                  │                   │
         │                  │                   │
         ▼                  ▼                   ▼
┌─────────────────────────────────────────────────────────┐
│              Processing & Storage Layer                  │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Chunking   │  │  ChromaDB    │  │   SQLite     │ │
│  │ (chunking.py)│  │  (vectors)   │  │  (metadata)  │ │
│  └──────────────┘  └──────────────┘  └──────────────┘ │
└─────────────────────────────────────────────────────────┘
                             │
                             ▼
                    ┌────────────────┐
                    │  Ollama (LLM)  │
                    │   llama3:8b    │
                    └────────────────┘
```

## Data Flow

### 1. Scraping Flow
```
User Request → /scrape endpoint
    ↓
Validate URL & Check Rate Limit
    ↓
scraper.py: Crawl website(s)
    ↓
Extract text from HTML/PDF
    ↓
chunking.py: Split into semantic chunks
    ↓
├─→ vector_store.py: Create embeddings & store in ChromaDB
└─→ database.py: Store metadata in SQLite
    ↓
Return success message to user
```

### 2. Question-Answering Flow
```
User Question → /chat endpoint
    ↓
Get/Create Session
    ↓
Load Conversation History (from SQLite)
    ↓
vector_store.py: Search for relevant chunks
    ↓
Retrieve top K similar chunks with scores
    ↓
Format prompt with:
  • Retrieved context
  • Conversation history
  • User question
    ↓
Send to Ollama LLM
    ↓
Receive answer
    ↓
database.py: Save question & answer to history
    ↓
Return answer + sources to user
```

## Component Responsibilities

### app.py (Main Application)
- API endpoint routing
- Request validation
- Session management
- Rate limiting
- Response formatting
- Error handling

### config.py (Configuration)
- Environment variables
- Default values
- Configuration validation

### database.py (Data Persistence)
**Models:**
- `Website` - Scraped websites
- `Document` - Individual pages/PDFs
- `DocumentChunk` - Text chunks
- `ChatSession` - User sessions
- `ChatMessage` - Q&A history

### vector_store.py (Semantic Search)
- Generate embeddings using sentence-transformers
- Store vectors in ChromaDB
- Similarity search
- Score filtering

### scraper.py (Web Scraping)
- Multi-page crawling
- HTML parsing (BeautifulSoup)
- PDF extraction (PyPDF2)
- URL validation
- Domain filtering

### chunking.py (Text Processing)
- Semantic text splitting
- Overlap management
- Context preservation

## Storage Architecture

### SQLite Database (askdocs.db)
```
websites
├── id (PK)
├── url
├── scraped_at
└── page_count

documents
├── id (PK)
├── website_id (FK)
├── url
├── title
├── content
└── content_hash

document_chunks
├── id (PK)
├── document_id (FK)
├── chunk_text
├── chunk_index
└── embedding_id → ChromaDB

chat_sessions
├── id (PK)
├── session_id
├── created_at
└── last_active

chat_messages
├── id (PK)
├── session_id (FK)
├── role (user/assistant)
├── content
├── sources (JSON)
└── created_at
```

### ChromaDB (chroma_db/)
```
Collection: "documents"
├── embeddings (768-dim vectors)
├── documents (text chunks)
└── metadata
    ├── website_url
    ├── source_url
    ├── title
    └── chunk_index
```

## Security Layers

```
┌─────────────────────────────────┐
│     Rate Limiting               │  ← Prevent abuse
├─────────────────────────────────┤
│     URL Validation              │  ← Block malicious URLs
├─────────────────────────────────┤
│     Domain Whitelisting         │  ← Restrict scraping scope
├─────────────────────────────────┤
│     Content Size Limits         │  ← Prevent DoS
├─────────────────────────────────┤
│     Input Sanitization          │  ← Clean user inputs
├─────────────────────────────────┤
│     Session Isolation           │  ← User privacy
└─────────────────────────────────┘
```

## Deployment Options

### Option 1: Local Development
```
Python app.py
├── SQLite (local file)
├── ChromaDB (local folder)
└── Ollama (localhost:11434)
```

### Option 2: Docker (Single Container)
```
Docker Container
├── Flask app
├── SQLite (volume mounted)
├── ChromaDB (volume mounted)
└── → Ollama (host machine)
```

### Option 3: Docker Compose
```
docker-compose.yml
├── askdocs (container)
│   ├── Flask app
│   ├── SQLite (volume)
│   └── ChromaDB (volume)
└── → Ollama (separate service or host)
```

### Option 4: Production (Kubernetes/Cloud)
```
Load Balancer
    ↓
Multiple Flask Pods
    ↓
├── PostgreSQL (managed service)
├── ChromaDB (persistent volume)
└── Ollama (GPU instance)
```

## Performance Characteristics

### Scraping Performance
- Single page: 2-5 seconds
- Multi-page (10 pages): 30-60 seconds
- Limited by network and politeness delay

### Embedding Generation
- 1000 chunks: 10-30 seconds
- Cached after first generation
- CPU-bound (can use GPU with different config)

### Search Performance
- Vector search: <100ms for 1000s of chunks
- Scales logarithmically
- Memory usage: ~1MB per 1000 chunks

### Answer Generation
- Depends on Ollama model
- llama3:8b: 5-15 seconds
- llama3.2:1b: 2-5 seconds
- Can be streamed for better UX

## Monitoring Points

```
/health endpoint
├── Database connectivity
├── Vector store status
├── Component health
└── System stats

/stats endpoint
├── Total websites
├── Total documents
├── Total chunks
├── Active sessions
└── Total messages

Application logs
├── Request/response times
├── Error rates
├── Scraping progress
└── LLM response quality
```

This architecture provides:
✅ Scalability
✅ Maintainability
✅ Security
✅ Observability
✅ Performance
