# 🚀 Quick Start Guide - AskDocs Production Edition

## Prerequisites
- Python 3.11+ installed
- Ollama installed and running
- Git (optional, for version control)

## Installation Steps

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

This will install:
- Flask & Flask-CORS (web framework)
- ChromaDB & sentence-transformers (vector search)
- SQLAlchemy (database)
- BeautifulSoup4, requests, selenium (web scraping)
- PyPDF2, pdfplumber (PDF processing)
- Flask-Limiter, validators (security)
- And more...

**Note:** Installation may take 5-10 minutes due to heavy ML packages.

### 2. Set Up Environment
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env if needed (optional for local development)
```

### 3. Initialize Database
```bash
python init_db.py
```

This creates:
- `askdocs.db` - SQLite database
- `chroma_db/` - Vector embeddings storage

### 4. Start Ollama
```bash
# In a separate terminal
ollama serve

# Pull a model (if not already done)
ollama pull llama3:8b
```

### 5. Run the Application
```bash
python app.py
```

You should see:
```
Starting AskDocs server
Ollama URL: http://127.0.0.1:11434/api/generate
Ollama Model: llama3:8b
Available endpoints:
  GET  /health - Health check
  POST /scrape - Scrape documentation
  POST /chat - Ask questions
  ...
```

### 6. Test the System (Optional)
```bash
# In another terminal
python test_system.py
```

## Using the System

### 1. Check Health
```bash
curl http://localhost:5000/health
```

### 2. Scrape Documentation
```bash
curl -X POST http://localhost:5000/scrape \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://flask.palletsprojects.com/",
    "recursive": true
  }'
```

**Response:**
```json
{
  "message": "Successfully scraped 15 pages and created 87 chunks.",
  "pages_scraped": 15
}
```

### 3. Ask Questions
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How do I create a Flask route?"
  }'
```

**Response:**
```json
{
  "answer": "To create a Flask route, use the @app.route() decorator...",
  "sources": [
    {
      "url": "https://flask.palletsprojects.com/en/3.0.x/quickstart/",
      "title": "Quickstart",
      "score": 0.89
    }
  ],
  "session_id": "abc-123-def-456"
}
```

### 4. View Statistics
```bash
curl http://localhost:5000/stats
```

## Docker Deployment

### Quick Start
```bash
# Build and run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Manual Docker
```bash
# Build
docker build -t askdocs .

# Run
docker run -d \
  -p 5000:5000 \
  -v $(pwd)/data:/app/data \
  -e OLLAMA_URL=http://host.docker.internal:11434/api/generate \
  --name askdocs \
  askdocs

# Check logs
docker logs -f askdocs
```

## Common Issues

### "Cannot connect to Ollama"
**Problem:** Ollama is not running or not accessible.

**Solution:**
```bash
# Check if Ollama is running
ollama list

# If not, start it
ollama serve

# In Docker, use host.docker.internal instead of localhost
```

### "Import errors" in IDE
**Problem:** Packages not installed in the Python environment.

**Solution:**
```bash
# Make sure virtual environment is activated
# On Windows:
.\env\Scripts\activate

# On Mac/Linux:
source env/bin/activate

# Install packages
pip install -r requirements.txt
```

### Database errors
**Problem:** Database not initialized.

**Solution:**
```bash
python init_db.py
```

### Slow responses
**Problem:** Ollama model is large or system is slow.

**Solution:**
- Use a smaller model: `ollama pull llama3.2:1b`
- Update `.env`: `OLLAMA_MODEL=llama3.2:1b`
- Reduce `TOP_K_RESULTS` in `.env`

## Configuration Tips

### For Development
```env
FLASK_ENV=development
DEBUG=True
LOG_LEVEL=DEBUG
RATE_LIMIT_ENABLED=false
```

### For Production
```env
FLASK_ENV=production
DEBUG=False
LOG_LEVEL=INFO
RATE_LIMIT_ENABLED=true
```

### Performance Tuning
```env
# Smaller chunks = faster processing, less context
CHUNK_SIZE=500
CHUNK_OVERLAP=100

# Fewer results = faster responses
TOP_K_RESULTS=3

# Limit scraping
MAX_PAGES_PER_SITE=20
```

## Next Steps

1. **Try with your own documentation:**
   ```bash
   curl -X POST http://localhost:5000/scrape \
     -H "Content-Type: application/json" \
     -d '{"url": "https://your-docs-site.com"}'
   ```

2. **Build a frontend:**
   - See `templates/index.html` for basic UI
   - Build React/Vue app that calls these APIs

3. **Monitor in production:**
   - Check `/health` regularly
   - View `/stats` for usage
   - Monitor logs for errors

4. **Scale up:**
   - Switch to PostgreSQL for better performance
   - Use Redis for rate limiting storage
   - Deploy with Kubernetes or cloud services

## Files Reference

| File | Purpose |
|------|---------|
| `app.py` | Main Flask application |
| `config.py` | Configuration management |
| `database.py` | Database models |
| `vector_store.py` | ChromaDB integration |
| `scraper.py` | Web scraping logic |
| `chunking.py` | Text processing |
| `setup.py` | Automated setup |
| `test_system.py` | System tests |
| `.env` | Environment configuration |
| `requirements.txt` | Python dependencies |

## Support

- Check `README.md` for full documentation
- Check `UPGRADE_SUMMARY.md` for what changed
- Run `python test_system.py` to diagnose issues

## Success Criteria

✅ Health check returns "healthy"
✅ Can scrape a website successfully  
✅ Can ask questions and get answers with sources
✅ Conversation history persists
✅ Source citations are shown

You're ready to deploy! 🎉
