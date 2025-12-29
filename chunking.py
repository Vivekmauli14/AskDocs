"""
Text chunking utilities with semantic awareness.
"""
import re
from typing import List
import config

class TextChunker:
    """Advanced text chunking with overlap and semantic boundaries."""
    
    def __init__(self, chunk_size=None, chunk_overlap=None):
        self.chunk_size = chunk_size or config.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or config.CHUNK_OVERLAP
        self.separators = ["\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " "]
    
    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into chunks with semantic boundaries.
        
        Args:
            text: Text to chunk
            
        Returns:
            List of text chunks
        """
        if not text or len(text.strip()) == 0:
            return []
        
        # Clean the text
        text = self._clean_text(text)
        
        # If text is smaller than chunk size, return as is
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        current_chunk = ""
        
        # Split by separators in order of preference
        segments = self._split_by_separators(text)
        
        for segment in segments:
            # If adding this segment exceeds chunk size
            if len(current_chunk) + len(segment) > self.chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    # Keep overlap from the end
                    overlap = self._get_overlap(current_chunk)
                    current_chunk = overlap + segment
                else:
                    # Segment itself is too large, force split
                    current_chunk = segment
            else:
                current_chunk += segment
        
        # Add the last chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()
    
    def _split_by_separators(self, text: str) -> List[str]:
        """Split text by separators in order of preference."""
        segments = [text]
        
        for separator in self.separators:
            new_segments = []
            for segment in segments:
                if separator in segment:
                    parts = segment.split(separator)
                    for i, part in enumerate(parts):
                        if i < len(parts) - 1:
                            new_segments.append(part + separator)
                        else:
                            new_segments.append(part)
                else:
                    new_segments.append(segment)
            segments = new_segments
        
        return [s for s in segments if s.strip()]
    
    def _get_overlap(self, text: str) -> str:
        """Get overlap text from the end of a chunk."""
        if len(text) <= self.chunk_overlap:
            return text
        
        # Try to find a sentence boundary for overlap
        overlap_text = text[-self.chunk_overlap:]
        
        # Find the first sentence boundary
        for separator in [". ", "! ", "? ", "\n"]:
            if separator in overlap_text:
                idx = overlap_text.index(separator)
                return overlap_text[idx + len(separator):]
        
        return overlap_text

def chunk_document(text: str, metadata: dict = None) -> List[dict]:
    """
    Chunk a document and return chunks with metadata.
    
    Args:
        text: Document text
        metadata: Optional metadata to attach to each chunk
        
    Returns:
        List of dictionaries with 'text' and 'metadata' keys
    """
    chunker = TextChunker()
    chunks = chunker.chunk_text(text)
    
    result = []
    for i, chunk in enumerate(chunks):
        chunk_data = {
            'text': chunk,
            'metadata': {
                'chunk_index': i,
                'total_chunks': len(chunks),
                **(metadata or {})
            }
        }
        result.append(chunk_data)
    
    return result
