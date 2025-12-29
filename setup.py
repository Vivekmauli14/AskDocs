"""
Quick setup script for AskDocs
"""
import subprocess
import sys
import os

def run_command(cmd, description):
    """Run a command and print status."""
    print(f"\n{'='*60}")
    print(f"⚙️  {description}")
    print(f"{'='*60}")
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} - Success")
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Failed")
        if e.stderr:
            print(f"Error: {e.stderr}")
        return False

def main():
    print("""
    ╔═══════════════════════════════════════════════════╗
    ║          AskDocs Setup Script                     ║
    ║  Production-Ready RAG System for Documentation    ║
    ╚═══════════════════════════════════════════════════╝
    """)
    
    # Check Python version
    if sys.version_info < (3, 11):
        print("⚠️  Warning: Python 3.11+ is recommended")
    
    # Install dependencies
    if not run_command(
        f"{sys.executable} -m pip install -r requirements.txt",
        "Installing dependencies"
    ):
        print("\n⚠️  Failed to install dependencies. Please check your internet connection.")
        return
    
    # Create .env file if it doesn't exist
    if not os.path.exists('.env'):
        print("\n📝 Creating .env file from template...")
        try:
            with open('.env.example', 'r') as src, open('.env', 'w') as dst:
                dst.write(src.read())
            print("✅ Created .env file")
        except Exception as e:
            print(f"❌ Failed to create .env file: {e}")
    else:
        print("\n✅ .env file already exists")
    
    # Initialize database
    if run_command(
        f"{sys.executable} init_db.py",
        "Initializing database"
    ):
        print("✅ Database initialized")
    
    # Create directories
    print("\n📁 Creating necessary directories...")
    os.makedirs('chroma_db', exist_ok=True)
    os.makedirs('data', exist_ok=True)
    print("✅ Directories created")
    
    print("""
    
    ╔═══════════════════════════════════════════════════╗
    ║              Setup Complete! 🎉                   ║
    ╚═══════════════════════════════════════════════════╝
    
    Next steps:
    
    1. Make sure Ollama is running:
       ollama serve
       ollama pull llama3:8b
    
    2. Start the application:
       python app.py
    
    3. Open your browser to:
       http://localhost:5000/health
    
    4. API Endpoints:
       POST /scrape - Scrape documentation
       POST /chat   - Ask questions
       GET  /health - Check system status
       GET  /stats  - View statistics
    
    📖 See README.md for full documentation
    
    """)

if __name__ == "__main__":
    main()
