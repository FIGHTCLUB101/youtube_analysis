"""
Phase 4A: OCR Text Extraction from Frames
Extract text using EasyOCR with caching
"""

import logging
import json
from pathlib import Path
from typing import Dict, List, Optional
import hashlib
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

# Global model cache
_ocr_model = None


class OCRExtractor:
    """Extract text from frames using EasyOCR"""
    
    def __init__(self, output_dir: str = "data/analysis", languages: List[str] = None):
        """Initialize OCR extractor"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.languages = languages or ['en']
        self.model = None
        self.frame_hash_cache = {}
        logger.info(f"OCRExtractor initialized: languages={self.languages}")
    
    def _get_model(self):
        """Lazy load EasyOCR model (singleton pattern)"""
        global _ocr_model
        
        if _ocr_model is None:
            try:
                import easyocr
                logger.info("Loading EasyOCR model...")
                _ocr_model = easyocr.Reader(self.languages, gpu=False)
                logger.info("EasyOCR model loaded")
            except ImportError:
                raise ImportError("Please install easyocr: pip install easyocr")
        
        self.model = _ocr_model
        return self.model
    
    def extract(self, frame_path: str) -> Dict:
        """
        Extract text from frame
        
        Args:
            frame_path: Path to frame image
        
        Returns:
            Dict with extracted text and confidence
        """
        try:
            frame_path = Path(frame_path)
            
            if not frame_path.exists():
                raise FileNotFoundError(f"Frame not found: {frame_path}")
            
            # Check if similar frame was already processed
            frame_hash = self._get_frame_hash(frame_path)
            if frame_hash in self.frame_hash_cache:
                logger.debug(f"Using cached OCR result for {frame_path.name}")
                return self.frame_hash_cache[frame_hash]
            
            logger.debug(f"Extracting text from: {frame_path.name}")
            
            # Get model
            model = self._get_model()
            
            # Run OCR
            results = model.readtext(str(frame_path), detail=1)
            
            # Process results
            text_blocks = []
            full_text = []
            confidences = []
            
            for (bbox, text, confidence) in results:
                text_blocks.append({
                    'text': text,
                    'confidence': float(confidence),
                    'bounding_box': bbox.tolist() if hasattr(bbox, 'tolist') else bbox
                })
                full_text.append(text)
                confidences.append(confidence)
            
            result = {
                'frame_path': str(frame_path),
                'text_detected': len(text_blocks) > 0,
                'full_text': ' '.join(full_text),
                'confidence': float(sum(confidences) / len(confidences)) if confidences else 0,
                'text_blocks': text_blocks,
                'block_count': len(text_blocks)
            }
            
            # Cache result
            self.frame_hash_cache[frame_hash] = result
            
            return result
        
        except Exception as e:
            logger.error(f"OCR extraction failed for {frame_path}: {e}")
            return {
                'frame_path': str(frame_path),
                'text_detected': False,
                'error': str(e)
            }
    
    def extract_batch(self, frame_paths: List[str], output_jsonl: str = None, num_workers: Optional[int] = 1) -> List[Dict]:
        """
        Extract text from multiple frames, optionally in parallel.

        Args:
            frame_paths: List of frame paths
            output_jsonl: Optional output JSONL file
            num_workers: Number of worker threads to use (default 1)

        Returns:
            List of extraction results
        """
        results: List[Dict] = []

        total = len(frame_paths)
        start_time = time.time()

        # Ensure model is ready (load lazily)
        model = self._get_model()

        def _process(path: str) -> Dict:
            # internal helper uses the same extract logic but avoids re-loading model
            return self.extract(path)

        if num_workers and num_workers > 1:
            logger.info(f"Starting OCR on {total} frames with {num_workers} workers")
            with ThreadPoolExecutor(max_workers=num_workers) as ex:
                # Use executor.map to preserve input order
                for idx, res in enumerate(ex.map(_process, frame_paths)):
                    results.append(res)
                    if (idx + 1) % 10 == 0 or (idx + 1) == total:
                        elapsed = time.time() - start_time
                        per = elapsed / (idx + 1)
                        eta = per * (total - (idx + 1))
                        logger.info(f"Processed {idx + 1}/{total} frames (ETA {eta:.1f}s)")
        else:
            for i, frame_path in enumerate(frame_paths):
                result = self.extract(frame_path)
                results.append(result)

                if (i + 1) % 10 == 0 or (i + 1) == total:
                    elapsed = time.time() - start_time
                    per = elapsed / (i + 1)
                    eta = per * (total - (i + 1))
                    logger.info(f"Processed {i + 1}/{total} frames (ETA {eta:.1f}s)")

        # Save to JSONL
        if output_jsonl:
            self._save_jsonl(results, output_jsonl)

        return results
    
    def _get_frame_hash(self, frame_path: Path) -> str:
        """Get hash of frame to detect duplicates"""
        try:
            with open(frame_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except Exception:
            return ""
    
    def _save_jsonl(self, results: List[Dict], output_path: str):
        """Save results to JSONL file"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            for result in results:
                f.write(json.dumps(result) + '\n')
        
        logger.info(f"OCR results saved: {output_path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    extractor = OCRExtractor()
    result = extractor.extract("data/frames/frame_0000_0.0s.jpg")
    print(json.dumps(result, indent=2))
