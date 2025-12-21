# """
# Phase 4A: OCR Text Extraction from Frames
# Extract text using EasyOCR with caching
# """

# import logging
# import json
# from pathlib import Path
# from typing import Dict, List, Optional
# import hashlib
# import time
# from concurrent.futures import ThreadPoolExecutor, as_completed

# logger = logging.getLogger(__name__)

# # Global model cache
# _ocr_model = None


# class OCRExtractor:
#     """Extract text from frames using EasyOCR"""
    
#     def __init__(self, output_dir: str = "data/analysis", languages: List[str] = None):
#         """Initialize OCR extractor"""
#         self.output_dir = Path(output_dir)
#         self.output_dir.mkdir(parents=True, exist_ok=True)
#         self.languages = languages or ['en']
#         self.model = None
#         self.frame_hash_cache = {}
#         logger.info(f"OCRExtractor initialized: languages={self.languages}")
    
#     def _get_model(self):
        
#         """Lazy load EasyOCR model (singleton pattern)"""
#         global _ocr_model
        
#         if _ocr_model is None:
#             try:
#                 import easyocr
#                 logger.info("Loading EasyOCR model...")
#                 _ocr_model = easyocr.Reader(self.languages, gpu=False)
#                 logger.info("EasyOCR model loaded")
#             except ImportError:
#                 raise ImportError("Please install easyocr: pip install easyocr")
        
#         self.model = _ocr_model
#         return self.model
    
#     def extract(self, frame_path: str) -> Dict:
#         """
#         Extract text from frame
        
#         Args:
#             frame_path: Path to frame image
        
#         Returns:
#             Dict with extracted text and confidence
#         """
#         try:
#             frame_path = Path(frame_path)
            
#             if not frame_path.exists():
#                 raise FileNotFoundError(f"Frame not found: {frame_path}")
            
#             # Check if similar frame was already processed
#             frame_hash = self._get_frame_hash(frame_path)
#             if frame_hash in self.frame_hash_cache:
#                 logger.debug(f"Using cached OCR result for {frame_path.name}")
#                 return self.frame_hash_cache[frame_hash]
            
#             logger.debug(f"Extracting text from: {frame_path.name}")
            
#             # Get model
#             model = self._get_model()
            
#             # Run OCR
#             results = model.readtext(str(frame_path), detail=1)
            
#             # Process results
#             text_blocks = []
#             full_text = []
#             confidences = []
            
#             for (bbox, text, confidence) in results:
#                 text_blocks.append({
#                     'text': text,
#                     'confidence': float(confidence),
#                     'bounding_box': bbox.tolist() if hasattr(bbox, 'tolist') else bbox
#                 })
#                 full_text.append(text)
#                 confidences.append(confidence)
            
#             result = {
#                 'frame_path': str(frame_path),
#                 'text_detected': len(text_blocks) > 0,
#                 'full_text': ' '.join(full_text),
#                 'confidence': float(sum(confidences) / len(confidences)) if confidences else 0,
#                 'text_blocks': text_blocks,
#                 'block_count': len(text_blocks)
#             }
            
#             # Cache result
#             self.frame_hash_cache[frame_hash] = result
            
#             return result
        
#         except Exception as e:
#             logger.error(f"OCR extraction failed for {frame_path}: {e}")
#             return {
#                 'frame_path': str(frame_path),
#                 'text_detected': False,
#                 'error': str(e)
#             }
    
#     def extract_batch(self, frame_paths: List[str], output_jsonl: str = None, num_workers: Optional[int] = 1) -> List[Dict]:
#         """
#         Extract text from multiple frames, optionally in parallel.

#         Args:
#             frame_paths: List of frame paths
#             output_jsonl: Optional output JSONL file
#             num_workers: Number of worker threads to use (default 1)

#         Returns:
#             List of extraction results
#         """
#         results: List[Dict] = []

#         total = len(frame_paths)
#         start_time = time.time()

#         # Ensure model is ready (load lazily)
#         model = self._get_model()

#         def _process(path: str) -> Dict:
#             # internal helper uses the same extract logic but avoids re-loading model
#             return self.extract(path)

#         if num_workers and num_workers > 1:
#             logger.info(f"Starting OCR on {total} frames with {num_workers} workers")
#             with ThreadPoolExecutor(max_workers=num_workers) as ex:
#                 # Use executor.map to preserve input order
#                 for idx, res in enumerate(ex.map(_process, frame_paths)):
#                     results.append(res)
#                     if (idx + 1) % 10 == 0 or (idx + 1) == total:
#                         elapsed = time.time() - start_time
#                         per = elapsed / (idx + 1)
#                         eta = per * (total - (idx + 1))
#                         logger.info(f"Processed {idx + 1}/{total} frames (ETA {eta:.1f}s)")
#         else:
#             for i, frame_path in enumerate(frame_paths):
#                 result = self.extract(frame_path)
#                 results.append(result)

#                 if (i + 1) % 10 == 0 or (i + 1) == total:
#                     elapsed = time.time() - start_time
#                     per = elapsed / (i + 1)
#                     eta = per * (total - (i + 1))
#                     logger.info(f"Processed {i + 1}/{total} frames (ETA {eta:.1f}s)")

#         # Save to JSONL
#         if output_jsonl:
#             self._save_jsonl(results, output_jsonl)

#         return results
    
#     def _get_frame_hash(self, frame_path: Path) -> str:
#         """Get hash of frame to detect duplicates"""
#         try:
#             with open(frame_path, 'rb') as f:
#                 return hashlib.md5(f.read()).hexdigest()
#         except Exception:
#             return ""
    
#     def _save_jsonl(self, results: List[Dict], output_path: str):
#         """Save results to JSONL file"""
#         output_path = Path(output_path)
#         output_path.parent.mkdir(parents=True, exist_ok=True)
        
#         with open(output_path, 'w') as f:
#             for result in results:
#                 f.write(json.dumps(result) + '\n')
        
#         logger.info(f"OCR results saved: {output_path}")


# if __name__ == "__main__":
#     logging.basicConfig(level=logging.INFO)
#     extractor = OCRExtractor()
#     result = extractor.extract("data/frames/frame_0000_0.0s.jpg")
#     print(json.dumps(result, indent=2))



# --------------------------------------------------------------

"""
Phase 4A: OCR Text Extraction from Frames
Extract text using EasyOCR with caching, memory management, and parallel processing
"""

import logging
import json
from pathlib import Path
from typing import Dict, List, Optional
import hashlib
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import gc

logger = logging.getLogger(__name__)

# Global model cache
_ocr_model = None


class OCRExtractor:
    """Extract text from frames using EasyOCR with optimized memory management"""
    
    def __init__(self, output_dir: str = "data/analysis", languages: List[str] = None):
        """Initialize OCR extractor with memory-efficient settings"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.languages = languages or ['en']
        self.model = None
        
        # Memory management settings
        self.frame_hash_cache = {}
        self.max_cache_size = 1000  # Limit cache size to prevent memory overflow
        self.cache_hits = 0
        self.cache_misses = 0
        
        logger.info(f"OCRExtractor initialized: languages={self.languages}, cache_size={self.max_cache_size}")
    
    def _get_model(self):
        """Lazy load EasyOCR model (singleton pattern for memory efficiency)"""
        global _ocr_model
        
        if _ocr_model is None:
            try:
                import easyocr
                logger.info("Loading EasyOCR model...")
                
                # Load model with optimized settings for CPU
                _ocr_model = easyocr.Reader(
                    self.languages, 
                    gpu=False,
                    model_storage_directory=str(self.output_dir / 'models'),
                    download_enabled=True
                )
                logger.info("EasyOCR model loaded successfully")
            except ImportError:
                raise ImportError("Please install easyocr: pip install easyocr")
            except Exception as e:
                logger.error(f"Failed to load EasyOCR model: {e}")
                raise
        
        self.model = _ocr_model
        return self.model
    
    def extract(self, frame_path: str) -> Dict:
        """
        Extract text from frame with caching and error handling
        
        Args:
            frame_path: Path to frame image
        
        Returns:
            Dict with extracted text and confidence
        """
        try:
            frame_path = Path(frame_path)
            
            if not frame_path.exists():
                raise FileNotFoundError(f"Frame not found: {frame_path}")
            
            # Check if similar frame was already processed (deduplication)
            frame_hash = self._get_frame_hash(frame_path)
            if frame_hash and frame_hash in self.frame_hash_cache:
                self.cache_hits += 1
                logger.debug(f"Using cached OCR result for {frame_path.name} (cache hits: {self.cache_hits})")
                cached_result = self.frame_hash_cache[frame_hash].copy()
                cached_result['from_cache'] = True
                return cached_result
            
            self.cache_misses += 1
            logger.debug(f"Extracting text from: {frame_path.name}")
            
            # Get model
            model = self._get_model()
            
            # Run OCR with error handling
            try:
                # Read text with detailed output
                results = model.readtext(
                    str(frame_path), 
                    detail=1,
                    paragraph=False,  # Don't combine into paragraphs
                    width_ths=0.7,    # Width threshold for text box merging
                    height_ths=0.7    # Height threshold for text box merging
                )
            except Exception as e:
                logger.warning(f"OCR failed for {frame_path.name}: {e}")
                results = []
            
            # Process results
            text_blocks = []
            full_text = []
            confidences = []
            
            for detection in results:
                if len(detection) >= 3:
                    bbox, text, confidence = detection[0], detection[1], detection[2]
                    
                    # Clean text
                    text = text.strip()
                    if not text:
                        continue
                    
                    # Convert bbox to list if needed
                    if hasattr(bbox, 'tolist'):
                        bbox = bbox.tolist()
                    elif isinstance(bbox, (tuple, list)) and len(bbox) > 0:
                        bbox = [list(point) if isinstance(point, (tuple, list)) else point for point in bbox]
                    
                    text_blocks.append({
                        'text': text,
                        'confidence': float(confidence),
                        'bounding_box': bbox,
                        'length': len(text)
                    })
                    full_text.append(text)
                    confidences.append(confidence)
            
            # Sort text blocks by vertical position (top to bottom reading order)
            if text_blocks:
                text_blocks.sort(key=lambda x: x['bounding_box'][0][1] if x['bounding_box'] else 0)
                full_text = [block['text'] for block in text_blocks]
            
            result = {
                'frame_path': str(frame_path),
                'frame_name': frame_path.name,
                'text_detected': len(text_blocks) > 0,
                'full_text': ' '.join(full_text),
                'confidence': float(sum(confidences) / len(confidences)) if confidences else 0.0,
                'confidence_min': float(min(confidences)) if confidences else 0.0,
                'confidence_max': float(max(confidences)) if confidences else 0.0,
                'text_blocks': text_blocks,
                'block_count': len(text_blocks),
                'total_characters': sum(len(block['text']) for block in text_blocks),
                'from_cache': False
            }
            
            # Cache result with memory management
            if frame_hash:
                self._add_to_cache(frame_hash, result)
            
            return result
        
        except Exception as e:
            logger.error(f"OCR extraction failed for {frame_path}: {e}")
            return {
                'frame_path': str(frame_path),
                'frame_name': frame_path.name if isinstance(frame_path, Path) else Path(frame_path).name,
                'text_detected': False,
                'full_text': '',
                'confidence': 0.0,
                'text_blocks': [],
                'block_count': 0,
                'error': str(e),
                'from_cache': False
            }
    
    def extract_batch(self, frame_paths: List[str], output_jsonl: str = None, 
                     num_workers: Optional[int] = 1, save_progress: bool = True) -> List[Dict]:
        """
        Extract text from multiple frames with parallel processing and progress saving
        
        Args:
            frame_paths: List of frame paths
            output_jsonl: Optional output JSONL file
            num_workers: Number of worker threads (default 1, use more for parallel processing)
            save_progress: Save progress incrementally to prevent data loss
        
        Returns:
            List of extraction results
        """
        results: List[Dict] = []
        total = len(frame_paths)
        
        if total == 0:
            logger.warning("No frame paths provided for OCR extraction")
            return results
        
        start_time = time.time()
        
        # Ensure model is loaded before parallel processing
        _ = self._get_model()
        
        logger.info(f"Starting OCR on {total} frames with {num_workers} worker(s)")
        
        # Progress tracking
        processed = 0
        save_interval = 50  # Save every 50 frames
        
        if num_workers and num_workers > 1:
            # Parallel processing
            with ThreadPoolExecutor(max_workers=num_workers) as executor:
                # Submit all tasks
                future_to_path = {
                    executor.submit(self.extract, path): (idx, path) 
                    for idx, path in enumerate(frame_paths)
                }
                
                # Process completed tasks in order
                for future in as_completed(future_to_path):
                    idx, path = future_to_path[future]
                    try:
                        result = future.result(timeout=30)  # 30 second timeout per frame
                        result['frame_index'] = idx
                        results.append(result)
                    except Exception as e:
                        logger.error(f"Failed to process frame {path}: {e}")
                        results.append({
                            'frame_path': str(path),
                            'frame_index': idx,
                            'text_detected': False,
                            'error': str(e)
                        })
                    
                    processed += 1
                    
                    # Progress reporting
                    if processed % 10 == 0 or processed == total:
                        elapsed = time.time() - start_time
                        rate = processed / elapsed if elapsed > 0 else 0
                        eta = (total - processed) / rate if rate > 0 else 0
                        logger.info(
                            f"Progress: {processed}/{total} frames "
                            f"({processed/total*100:.1f}%) | "
                            f"Rate: {rate:.1f} fps | "
                            f"ETA: {eta:.0f}s | "
                            f"Cache hits: {self.cache_hits}"
                        )
                    
                    # Save progress incrementally
                    if save_progress and processed % save_interval == 0:
                        self._save_progress(results, output_jsonl)
                        self._cleanup_memory()
        else:
            # Sequential processing
            for i, frame_path in enumerate(frame_paths):
                result = self.extract(frame_path)
                result['frame_index'] = i
                results.append(result)
                processed = i + 1
                
                # Progress reporting
                if processed % 10 == 0 or processed == total:
                    elapsed = time.time() - start_time
                    rate = processed / elapsed if elapsed > 0 else 0
                    eta = (total - processed) / rate if rate > 0 else 0
                    logger.info(
                        f"Progress: {processed}/{total} frames "
                        f"({processed/total*100:.1f}%) | "
                        f"Rate: {rate:.1f} fps | "
                        f"ETA: {eta:.0f}s | "
                        f"Cache hits: {self.cache_hits}"
                    )
                
                # Save progress incrementally
                if save_progress and processed % save_interval == 0:
                    self._save_progress(results, output_jsonl)
                    self._cleanup_memory()
        
        # Sort results by frame index to maintain order
        results.sort(key=lambda x: x.get('frame_index', 0))
        
        # Final statistics
        total_time = time.time() - start_time
        avg_time = total_time / total if total > 0 else 0
        
        stats = {
            'total_frames': total,
            'successful': sum(1 for r in results if r.get('text_detected', False)),
            'failed': sum(1 for r in results if 'error' in r),
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'cache_hit_rate': self.cache_hits / (self.cache_hits + self.cache_misses) * 100 if (self.cache_hits + self.cache_misses) > 0 else 0,
            'total_time_seconds': round(total_time, 2),
            'avg_time_per_frame': round(avg_time, 3),
            'processing_rate_fps': round(1/avg_time if avg_time > 0 else 0, 2)
        }
        
        logger.info(f"OCR Batch Complete: {json.dumps(stats, indent=2)}")
        
        # Save final results
        if output_jsonl:
            self._save_jsonl(results, output_jsonl)
            self._save_stats(stats, output_jsonl)
        
        # Final memory cleanup
        self._cleanup_memory()
        
        return results
    
    def _get_frame_hash(self, frame_path: Path) -> str:
        """Get hash of frame to detect duplicates with error handling"""
        try:
            # Read file in chunks for memory efficiency
            hasher = hashlib.md5()
            with open(frame_path, 'rb') as f:
                for chunk in iter(lambda: f.read(8192), b''):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception as e:
            logger.warning(f"Failed to hash frame {frame_path}: {e}")
            return ""
    
    def _add_to_cache(self, frame_hash: str, result: Dict):
        """Add result to cache with memory management"""
        # Check cache size and clean if needed
        if len(self.frame_hash_cache) >= self.max_cache_size:
            # Remove oldest entries (first 20%)
            entries_to_remove = int(self.max_cache_size * 0.2)
            keys_to_remove = list(self.frame_hash_cache.keys())[:entries_to_remove]
            for key in keys_to_remove:
                del self.frame_hash_cache[key]
            logger.debug(f"Cleaned cache: removed {entries_to_remove} old entries")
        
        # Add to cache (without error info to save memory)
        cache_entry = {
            'frame_path': result['frame_path'],
            'text_detected': result['text_detected'],
            'full_text': result['full_text'],
            'confidence': result['confidence'],
            'block_count': result['block_count']
        }
        self.frame_hash_cache[frame_hash] = cache_entry
    
    def _cleanup_memory(self):
        """Force garbage collection to free memory"""
        gc.collect()
    
    def _save_progress(self, results: List[Dict], output_path: str = None):
        """Save intermediate progress to prevent data loss"""
        if not output_path:
            output_path = self.output_dir / 'ocr_progress.jsonl'
        
        try:
            temp_path = Path(str(output_path) + '.tmp')
            with open(temp_path, 'w') as f:
                for result in results:
                    # Remove frame_index before saving
                    result_copy = result.copy()
                    result_copy.pop('frame_index', None)
                    f.write(json.dumps(result_copy) + '\n')
            
            # Atomic rename
            temp_path.replace(output_path)
            logger.debug(f"Progress saved: {len(results)} results")
        except Exception as e:
            logger.warning(f"Failed to save progress: {e}")
    
    def _save_jsonl(self, results: List[Dict], output_path: str):
        """Save results to JSONL file"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            for result in results:
                # Remove frame_index before saving
                result_copy = result.copy()
                result_copy.pop('frame_index', None)
                f.write(json.dumps(result_copy) + '\n')
        
        logger.info(f"OCR results saved: {output_path} ({len(results)} frames)")
    
    def _save_stats(self, stats: Dict, base_path: str):
        """Save processing statistics"""
        stats_path = Path(base_path).with_suffix('.stats.json')
        with open(stats_path, 'w') as f:
            json.dump(stats, f, indent=2)
        logger.info(f"Statistics saved: {stats_path}")
    
    def clear_cache(self):
        """Manually clear the cache"""
        self.frame_hash_cache.clear()
        self.cache_hits = 0
        self.cache_misses = 0
        logger.info("OCR cache cleared")
    
    def get_cache_stats(self) -> Dict:
        """Get current cache statistics"""
        return {
            'cache_size': len(self.frame_hash_cache),
            'max_cache_size': self.max_cache_size,
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'hit_rate': self.cache_hits / (self.cache_hits + self.cache_misses) * 100 
                       if (self.cache_hits + self.cache_misses) > 0 else 0
        }


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Test the OCR extractor
    extractor = OCRExtractor()
    
    # Test single frame
    test_frame = "data/frames/frame_0000_0.0s.jpg"
    if Path(test_frame).exists():
        result = extractor.extract(test_frame)
        print("\nSingle Frame OCR Result:")
        print(json.dumps(result, indent=2))
    
    # Test batch processing
    frame_dir = Path("data/frames")
    if frame_dir.exists():
        frame_paths = sorted(frame_dir.glob("frame_*.jpg"))[:10]  # Test with first 10 frames
        if frame_paths:
            print(f"\nTesting batch OCR on {len(frame_paths)} frames...")
            results = extractor.extract_batch(
                [str(p) for p in frame_paths],
                output_jsonl="test_ocr_results.jsonl",
                num_workers=2  # Use 2 workers for parallel processing
            )
            
            print(f"\nProcessed {len(results)} frames")
            print(f"Cache stats: {extractor.get_cache_stats()}")
    else:
        print("No frames found for testing. Run phase 3 first to extract frames.")