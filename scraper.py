"""
Advanced web scraping with multi-page support and document handling.
"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import hashlib
import time
from typing import List, Dict, Set, Optional
import validators
from concurrent.futures import ThreadPoolExecutor, as_completed
import PyPDF2
import io
import config

class WebScraper:
    """Advanced web scraper with multi-page support."""
    
    def __init__(self, max_pages=None, timeout=None):
        self.max_pages = max_pages or config.MAX_PAGES_PER_SITE
        self.timeout = timeout or config.SCRAPING_TIMEOUT
        self.visited_urls: Set[str] = set()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def scrape_website(self, url: str, recursive: bool = True) -> List[Dict]:
        """
        Scrape a website and return structured documents.
        
        Args:
            url: Starting URL
            recursive: Whether to follow links within the same domain
            
        Returns:
            List of document dictionaries with url, title, and content
        """
        if not self._is_valid_url(url):
            raise ValueError(f"Invalid URL: {url}")
        
        base_domain = urlparse(url).netloc
        documents = []
        to_visit = [url]
        
        while to_visit and len(self.visited_urls) < self.max_pages:
            current_url = to_visit.pop(0)
            
            if current_url in self.visited_urls:
                continue
            
            try:
                doc = self._scrape_single_page(current_url)
                if doc:
                    documents.append(doc)
                    self.visited_urls.add(current_url)
                    
                    # Find more links if recursive
                    if recursive and len(self.visited_urls) < self.max_pages:
                        new_links = self._extract_links(doc['raw_html'], current_url, base_domain)
                        to_visit.extend(new_links)
                
                # Be respectful - add delay
                time.sleep(0.5)
                
            except Exception as e:
                print(f"Error scraping {current_url}: {e}")
                continue
        
        return documents
    
    def _scrape_single_page(self, url: str) -> Optional[Dict]:
        """Scrape a single page."""
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            content_type = response.headers.get('Content-Type', '').lower()
            
            # Handle PDFs
            if 'application/pdf' in content_type:
                return self._process_pdf(url, response.content)
            
            # Handle HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove script and style elements
            for element in soup(['script', 'style', 'nav', 'footer', 'header']):
                element.decompose()
            
            # Extract title
            title = soup.find('title')
            title_text = title.get_text().strip() if title else url
            
            # Extract main content
            content = self._extract_content(soup)
            
            if not content or len(content) < 100:
                return None
            
            return {
                'url': url,
                'title': title_text,
                'content': content,
                'content_hash': hashlib.md5(content.encode()).hexdigest(),
                'raw_html': str(soup)
            }
            
        except Exception as e:
            print(f"Error processing {url}: {e}")
            return None
    
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Extract meaningful content from HTML."""
        # Try to find main content area
        main_content = (
            soup.find('main') or 
            soup.find('article') or 
            soup.find('div', {'class': ['content', 'main', 'documentation', 'docs']}) or
            soup.find('body')
        )
        
        if not main_content:
            return ""
        
        # Extract text from various elements
        text_parts = []
        
        for element in main_content.find_all(['p', 'pre', 'code', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
            text = element.get_text().strip()
            if len(text) > 20:  # Only meaningful text
                # Preserve code blocks with indentation
                if element.name in ['pre', 'code']:
                    text_parts.append(f"\n{text}\n")
                else:
                    text_parts.append(text)
        
        return " ".join(text_parts)
    
    def _extract_links(self, html: str, base_url: str, base_domain: str) -> List[str]:
        """Extract links from HTML that belong to the same domain."""
        soup = BeautifulSoup(html, 'html.parser')
        links = []
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            
            # Convert to absolute URL
            absolute_url = urljoin(base_url, href)
            
            # Parse URL
            parsed = urlparse(absolute_url)
            
            # Only include same domain, http(s), and not already visited
            if (parsed.netloc == base_domain and 
                parsed.scheme in ['http', 'https'] and
                absolute_url not in self.visited_urls and
                not self._is_excluded_url(absolute_url)):
                links.append(absolute_url)
        
        return list(set(links))  # Remove duplicates
    
    def _process_pdf(self, url: str, content: bytes) -> Optional[Dict]:
        """Process PDF content."""
        try:
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
            text_parts = []
            
            for page in pdf_reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)
            
            full_text = " ".join(text_parts)
            
            if len(full_text) < 100:
                return None
            
            return {
                'url': url,
                'title': url.split('/')[-1],
                'content': full_text,
                'content_hash': hashlib.md5(full_text.encode()).hexdigest(),
                'raw_html': ''
            }
            
        except Exception as e:
            print(f"Error processing PDF {url}: {e}")
            return None
    
    def _is_valid_url(self, url: str) -> bool:
        """Validate URL."""
        if not validators.url(url):
            return False
        
        # Check against allowed domains if configured
        if config.ALLOWED_DOMAINS:
            domain = urlparse(url).netloc
            return any(allowed in domain for allowed in config.ALLOWED_DOMAINS)
        
        return True
    
    def _is_excluded_url(self, url: str) -> bool:
        """Check if URL should be excluded."""
        excluded_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.css', '.js', '.ico', '.svg']
        excluded_patterns = ['login', 'signup', 'logout', 'admin']
        
        url_lower = url.lower()
        
        # Check extensions
        if any(url_lower.endswith(ext) for ext in excluded_extensions):
            return True
        
        # Check patterns
        if any(pattern in url_lower for pattern in excluded_patterns):
            return True
        
        return False
    
    def reset(self):
        """Reset the scraper state."""
        self.visited_urls.clear()


def scrape_with_timeout(url: str, recursive: bool = True, max_pages: int = None) -> List[Dict]:
    """
    Scrape a website with all the bells and whistles.
    
    Args:
        url: Starting URL
        recursive: Whether to crawl multiple pages
        max_pages: Maximum number of pages to scrape
        
    Returns:
        List of document dictionaries
    """
    scraper = WebScraper(max_pages=max_pages)
    return scraper.scrape_website(url, recursive=recursive)
