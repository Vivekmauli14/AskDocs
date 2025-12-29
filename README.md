# AskDocs - Production-Ready RAG System

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A production-ready Retrieval-Augmented Generation (RAG) system that allows SMEs to provide their documentation websites and ask questions about them using AI.

## 🚀 Features

### Core Functionality
- **Multi-page Web Scraping** - Recursively crawl documentation websites
- **PDF Support** - Extract and process PDF documents
- **Semantic Search** - Vector embeddings with ChromaDB for accurate retrieval
- **Conversation History** - Maintains context across multiple questions
- **Source Citations** - Shows which documents were used to generate answers

### Production Features
- **Data Persistence** - SQLite database for all data (upgrade to PostgreSQL easily)
- **Vector Storage** - ChromaDB for efficient similarity search
- **Smart Chunking** - Semantic text chunking with overlap
- **Rate Limiting** - Protect your endpoints from abuse
- **Session Management** - Track user conversations
- **Health Checks** - Monitor system status
- **Structured Logging** - Debug and monitor in production
- **Security** - URL validation, domain restrictions, content size limits

## 📋 Requirements

- Python 3.11+
- Ollama (running locally or accessible via network)
- Docker (optional, for containerized deployment)

## 🛠️ Installation

### Local Development

1. **Clone the repository**
```bash
git clone <your-repo>
cd AskDocs
```

2. **Create virtual environment**
```bash
python -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. **Initialize the database**
```bash
python init_db.py
```

6. **Start Ollama** (if not already running)
```bash
ollama serve
ollama pull llama3:8b  # Or your preferred model
```

7. **Run the application**
```bash
python app.py
```

The server will start on `http://localhost:5000`

### Docker Deployment

1. **Build the image**
```bash
docker build -t askdocs .
```

2. **Run the container**
```bash
docker run -d \
  -p 5000:5000 \
  -v $(pwd)/data:/app/data \
  -e OLLAMA_URL=http://host.docker.internal:11434/api/generate \
  --name askdocs \
  askdocs
```

## 📚 API Endpoints

### Health Check
```http
GET /health
```
Returns system health status and statistics.

### Scrape Documentation
```http
POST /scrape
Content-Type: application/json

{
  "url": "https://docs.example.com",
  "recursive": true
}
```

### Ask Questions
```http
POST /chat
Content-Type: application/json

{
  "query": "How do I configure authentication?"
}
```

Response includes answer and source citations:
```json
{
  "answer": "According to the documentation...",
  "sources": [
    {
      "url": "https://docs.example.com/auth",
      "title": "Authentication Guide",
      "score": 0.89
    }
  ],
  "session_id": "abc-123"
}
```

### Get Conversation History
```http
GET /history
```

### Clear Session
```http
POST /clear
```

### System Statistics
```http
GET /stats
```

## ⚙️ Configuration

All configuration is managed through environment variables. See [.env.example](.env.example) for all options.

Key configurations:
- `OLLAMA_URL` - Ollama API endpoint
- `OLLAMA_MODEL` - Model to use (llama3:8b, mistral, etc.)
- `MAX_PAGES_PER_SITE` - Limit scraping depth
- `CHUNK_SIZE` - Text chunk size for embeddings
- `TOP_K_RESULTS` - Number of context chunks to retrieve
- `RATE_LIMIT_ENABLED` - Enable/disable rate limiting

## 🏗️ Architecture

```
┌─────────────┐
│   User      │
└─────┬───────┘
      │
┌─────▼────────────────┐
│   Flask API          │
│  (app.py)            │
└─────┬────────────────┘
      │
      ├──────────────────────┐
      │                      │
┌─────▼─────────┐    ┌──────▼──────────┐
│  Web Scraper  │    │  Vector Store   │
│  (scraper.py) │    │  (ChromaDB)     │
└─────┬─────────┘    └──────┬──────────┘
      │                      │
┌─────▼──────────────────────▼─────┐
│        SQLite Database            │
│  (Websites, Documents, Chunks,    │
│   Sessions, Messages)             │
└───────────────────────────────────┘
           │
    ┌──────▼──────┐
    │   Ollama    │
    │   (LLM)     │
    └─────────────┘
```

## 📁 Project Structure

```
AskDocs/
├── app.py              # Main Flask application
├── config.py           # Configuration management
├── database.py         # SQLAlchemy models
├── vector_store.py     # ChromaDB integration
├── scraper.py          # Web scraping logic
├── chunking.py         # Text chunking utilities
├── init_db.py          # Database initialization
├── requirements.txt    # Python dependencies
├── Dockerfile          # Container definition
├── .env.example        # Environment variables template
└── templates/
    └── index.html      # Web interface (if any)
```

## 🔒 Security

- **URL Validation** - Validates all URLs before scraping
- **Domain Whitelisting** - Optional restriction to specific domains
- **Rate Limiting** - Prevents abuse of endpoints
- **Content Size Limits** - Prevents DoS via large uploads
- **Session Management** - Isolated user sessions
- **Input Sanitization** - All inputs are validated and cleaned

## 📈 Performance Optimization

- **Chunking with Overlap** - Better context preservation
- **Semantic Search** - More accurate than keyword matching
- **Caching** - Vector embeddings cached for reuse
- **Batch Processing** - Efficient document processing
- **Connection Pooling** - Database connection reuse

## 🐛 Troubleshooting

### Ollama Connection Issues
- Ensure Ollama is running: `ollama serve`
- Check OLLAMA_URL in .env matches your setup
- For Docker: use `host.docker.internal` instead of `localhost`

### Database Errors
- Run `python init_db.py` to initialize
- Check file permissions for SQLite database file

### Vector Store Issues
- Ensure `chroma_db` directory exists and is writable
- Delete and recreate if corrupted: `rm -rf chroma_db`

### Rate Limiting
- Adjust limits in .env if needed
- Set `RATE_LIMIT_ENABLED=false` to disable during testing

## 🚦 Future Enhancements

- [ ] Web UI for easier interaction
- [ ] Support for more document types (DOCX, Markdown)
- [ ] Streaming responses for better UX
- [ ] Multiple LLM provider support
- [ ] Advanced analytics dashboard
- [ ] Multi-tenant support
- [ ] Elasticsearch integration for hybrid search

## 📝 License

MIT License - see LICENSE file for details

## 🤝 Contributing

Contributions are welcome! Please open an issue or PR.

## 📧 Support

For issues and questions, please open a GitHub issue.
