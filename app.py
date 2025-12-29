import json
import requests
from bs4 import BeautifulSoup
from flask import Flask, request, jsonify
from flask_cors import CORS
import time # For retry logic
import os # Import os to read environment variables

# --- Globals ---
# We will store the scraped text chunks in memory.
scraped_data = []

# --- Ollama Configuration ---
# On Windows/macOS with Docker Desktop, use 'host.docker.internal'
# to allow the Docker container to access Ollama running on your host machine.
# If running Python directly on host (not in Docker), use 'http://127.0.0.1:11434/api/generate'
# OLLAMA_URL = "http://host.docker.internal:11434/api/generate"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
# Read model from environment variable, default to 'llama3:8b' if not set
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3:8b")

# --- 1. Scraper ---
def scrape_website(url):
    """
    Scrapes a website, extracts text from paragraphs and code blocks,
    and splits it into manageable chunks.
    """
    global scraped_data
    scraped_data = [] # Clear old data
    try:
        response = requests.get(url)
        response.raise_for_status()  # Raise an error for bad responses

        soup = BeautifulSoup(response.text, 'html.parser')

        # Find all text in paragraphs (<p>) and code blocks (<pre>, <code>)
        # You can customize these tags based on your target documentation
        text_elements = soup.find_all(['p', 'pre', 'code'])
        
        print(f"Found {len(text_elements)} text elements.")

        for element in text_elements:
            text = element.get_text().strip()
            if len(text) > 50: # Only keep meaningful chunks
                # Clean up whitespace
                cleaned_text = " ".join(text.split())
                scraped_data.append(cleaned_text)
        
        print(f"Successfully scraped and stored {len(scraped_data)} chunks.")
        return True, f"Successfully scraped {len(scraped_data)} chunks."
    
    except requests.RequestException as e:
        print(f"Error scraping {url}: {e}")
        return False, f"Error scraping website: {e}"
    except Exception as e:
        print(f"An unexpected error occurred during scraping: {e}")
        return False, f"An unexpected error occurred: {e}"

# --- 2. Simple "Retrieval" (Keyword Search) ---
def find_relevant_context(query, top_k=3):
    """
    Finds the most relevant text chunks based on simple keyword matching.
    This is the "R" in RAG (Retrieval).
    """
    if not scraped_data:
        return []

    query_words = set(query.lower().split())
    
    # Score chunks based on how many query words they contain
    scored_chunks = []
    for chunk in scraped_data:
        chunk_words = set(chunk.lower().split())
        common_words = query_words.intersection(chunk_words)
        score = len(common_words)
        
        if score > 0:
            scored_chunks.append((score, chunk))
    
    # Sort by score descending
    scored_chunks.sort(key=lambda x: x[0], reverse=True)
    
    # Return the text of the top_k chunks
    return [chunk for score, chunk in scored_chunks[:top_k]]

# --- 3. Gen AI Answer Generation (Ollama) ---
def generate_answer_sync(query, context):
    """
    Calls a local Ollama model to generate an answer based on the query and context.
    """
    
    system_prompt = (
        "You are a helpful assistant for answering questions about a specific documentation."
        "Use ONLY the provided context to answer the user's question."
        "If the answer is not found in the context, say 'I could not find an answer in the provided documentation.'"
    )
    
    context_str = "\n".join(context) if context else "No context found."
    
    # Format the prompt for Ollama
    full_prompt = f"""
    Context:
    ---
    {context_str}
    ---
    
    Question:
    {query}
    """

    payload = {
        "model": OLLAMA_MODEL,
        "system": system_prompt,
        "prompt": full_prompt,
        "stream": False # We want a single JSON response
    }

    try:
        # Use exponential backoff with requests
        max_retries = 3
        delay = 2
        for attempt in range(max_retries):
            try:
                # Note: The URL is http, not https
                # Increased timeout to 300 seconds (5 minutes)
                response = requests.post(OLLAMA_URL, json=payload, headers={'Content-Type': 'application/json'}, timeout=300) 
                response.raise_for_status() # Raise HTTPError for bad responses
                
                result = response.json()
                answer = result.get('response', '')
                
                if answer:
                    return answer.strip()
                else:
                    print(f"Warning: Empty response from Ollama. Full response: {result}")
                    return "Sorry, I received an empty response from the local AI model."
                    
            except requests.exceptions.ConnectionError as e:
                print(f"Ollama connection error: {e}")
                if attempt + 1 == max_retries:
                    # Updated error message to include the model being tried
                    return f"Error: Could not connect to Ollama at {OLLAMA_URL}. Please ensure Ollama is running and accessible."
                print(f"Retrying in {delay}s...")
                time.sleep(delay)
                delay *= 2
            
            except requests.exceptions.RequestException as e:
                print(f"API call attempt {attempt + 1} failed: {e}")
                if attempt + 1 == max_retries:
                    print(f"Error: Max retries exceeded for Ollama. {e}")
                    # More specific error
                    return f"Error: Failed to get response from Ollama model '{OLLAMA_MODEL}' after {max_retries} attempts. Check if model exists and Ollama server logs."
                time.sleep(delay)
                delay *= 2
            
    except Exception as e:
        print(f"Error calling Ollama API: {e}")
        return f"Sorry, an error occurred while generating the answer: {e}"

# --- 4. Flask API Server ---
app = Flask(__name__)
CORS(app)  # Allow our HTML file to call this backend

@app.route('/scrape', methods=['POST'])
def handle_scrape():
    """
    API endpoint to trigger the scraper.
    Expects JSON: { "url": "https://..." }
    """
    data = request.json
    url = data.get('url')
    
    if not url:
        return jsonify({"error": "URL is required."}), 400
        
    print(f"Scraping requested for: {url}")
    success, message = scrape_website(url)
    
    if success:
        return jsonify({"message": message})
    else:
        return jsonify({"error": message}), 500

@app.route('/chat', methods=['POST'])
def handle_chat():
    """
    API endpoint to handle a user's chat message.
    Expects JSON: { "query": "..." }
    """
    data = request.json
    query = data.get('query')
    
    if not query:
        return jsonify({"error": "Query is required."}), 400
        
    if not scraped_data:
        return jsonify({"answer": "I have no documentation to read. Please scrape a website first."})

    # 1. Retrieve Context
    print(f"Finding context for query: {query}")
    context = find_relevant_context(query)
    print(f"Found context: {context}")

    # 2. Generate Answer (Synchronous version)
    answer = generate_answer_sync(query, context)
    
    return jsonify({"answer": answer})


if __name__ == '__main__':
    print(f"Starting Flask server on http://127.0.0.1:5000")
    print(f"Attempting to connect to Ollama at: {OLLAMA_URL} with model {OLLAMA_MODEL}")
    print("Test endpoints:")
    print("POST /scrape (with JSON {'url': '...'})")
    print("POST /chat (with JSON {'query': '...'})")
    # Note: When running in Docker, Flask's host must be '0.0.0.0'
    # This __main__ block is for local testing WITHOUT Docker.
    # The Dockerfile will use gunicorn which handles this.
    # For local testing, change OLLAMA_URL back to 'http://127.0.0.1:11434/api/generate'
    app.run(debug=True, port=5000)


