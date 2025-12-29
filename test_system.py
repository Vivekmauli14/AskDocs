"""
Test script to verify AskDocs setup and functionality
"""
import requests
import json
import time
import sys

BASE_URL = "http://localhost:5000"

def test_health():
    """Test health endpoint"""
    print("\n🔍 Testing health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed")
            print(f"   Status: {data.get('status')}")
            print(f"   Components: {data.get('components')}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to {BASE_URL}")
        print("   Make sure the server is running: python app.py")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_stats():
    """Test stats endpoint"""
    print("\n📊 Testing stats endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/stats", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Stats endpoint working")
            print(f"   Websites: {data.get('websites_scraped')}")
            print(f"   Documents: {data.get('documents')}")
            print(f"   Chunks: {data.get('chunks')}")
            return True
        else:
            print(f"❌ Stats failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_scrape():
    """Test scraping a small documentation page"""
    print("\n🕷️  Testing scrape endpoint...")
    print("   Note: This uses a test URL. May take 10-30 seconds...")
    
    # Use a small, simple documentation page
    test_url = "https://httpbin.org/"
    
    try:
        payload = {
            "url": test_url,
            "recursive": False  # Just one page for testing
        }
        response = requests.post(
            f"{BASE_URL}/scrape",
            json=payload,
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Scraping successful")
            print(f"   {data.get('message')}")
            print(f"   Pages scraped: {data.get('pages_scraped')}")
            return True
        else:
            print(f"❌ Scraping failed: {response.status_code}")
            print(f"   {response.text}")
            return False
    except requests.exceptions.Timeout:
        print(f"❌ Scraping timed out (this might be due to Ollama being slow)")
        print(f"   Try running the scrape manually to verify")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_chat():
    """Test chat endpoint"""
    print("\n💬 Testing chat endpoint...")
    
    try:
        payload = {
            "query": "What endpoints are available?"
        }
        response = requests.post(
            f"{BASE_URL}/chat",
            json=payload,
            timeout=120
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Chat successful")
            print(f"   Answer: {data.get('answer')[:100]}...")
            if data.get('sources'):
                print(f"   Sources: {len(data.get('sources'))} documents")
            return True
        else:
            print(f"❌ Chat failed: {response.status_code}")
            print(f"   {response.text}")
            return False
    except requests.exceptions.Timeout:
        print(f"❌ Chat timed out")
        print(f"   This usually means Ollama is slow or not responding")
        print(f"   Check: ollama list")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    print("""
    ╔═══════════════════════════════════════════════════╗
    ║          AskDocs Test Suite                       ║
    ║  Testing production-ready features                ║
    ╚═══════════════════════════════════════════════════╝
    """)
    
    results = {}
    
    # Test 1: Health check
    results['health'] = test_health()
    if not results['health']:
        print("\n⚠️  Server is not running or not accessible")
        print("   Start the server with: python app.py")
        sys.exit(1)
    
    time.sleep(1)
    
    # Test 2: Stats
    results['stats'] = test_stats()
    time.sleep(1)
    
    # Test 3: Scrape (optional, as it takes time)
    print("\n❓ Would you like to test scraping? (takes 10-30 seconds)")
    print("   This will scrape httpbin.org as a test")
    choice = input("   Test scraping? (y/n): ").strip().lower()
    
    if choice == 'y':
        results['scrape'] = test_scrape()
        time.sleep(2)
        
        # Test 4: Chat (only if scrape worked)
        if results.get('scrape'):
            print("\n❓ Would you like to test chat? (requires Ollama, takes 10-60 seconds)")
            choice = input("   Test chat? (y/n): ").strip().lower()
            if choice == 'y':
                results['chat'] = test_chat()
    
    # Summary
    print("\n" + "="*60)
    print("📋 Test Summary")
    print("="*60)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    for test, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test.capitalize():15} {status}")
    
    print("="*60)
    print(f"   Results: {passed}/{total} tests passed")
    print("="*60)
    
    if passed == total:
        print("\n🎉 All tests passed! Your AskDocs installation is working perfectly!")
    elif passed > 0:
        print(f"\n⚠️  Some tests failed. Check the output above for details.")
    else:
        print(f"\n❌ All tests failed. Please check your setup.")
    
    print("\n📖 Next steps:")
    print("   1. Check README.md for usage instructions")
    print("   2. Use POST /scrape to add your documentation")
    print("   3. Use POST /chat to ask questions")
    print("   4. Check /health and /stats for monitoring")

if __name__ == "__main__":
    main()
