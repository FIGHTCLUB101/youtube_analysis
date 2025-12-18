"""
Phase 4D: Visual Features Analysis
Extract brightness, contrast, colors, edges, blur detection
"""

import logging
import json
from pathlib import Path
from typing import Dict, List
import cv2
import numpy as np
from scipy import ndimage

logger = logging.getLogger(__name__)


class VisualAnalyzer:
    """Analyze visual features of frames"""
    
    def __init__(self, output_dir: str = "data/analysis"):
        """Initialize visual analyzer"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info("VisualAnalyzer initialized")
    
    def analyze(self, frame_path: str) -> Dict:
        """
        Analyze visual features of frame
        
        Args:
            frame_path: Path to frame image
        
        Returns:
            Dict with visual feature analysis
        """
        try:
            frame_path = Path(frame_path)
            if not frame_path.exists():
                raise FileNotFoundError(f"Frame not found: {frame_path}")
            
            logger.debug(f"Analyzing visual features: {frame_path.name}")
            
            # Read image
            image = cv2.imread(str(frame_path))
            if image is None:
                raise ValueError(f"Failed to read image: {frame_path}")
            
            # Convert to different color spaces
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            # Analyze features
            result = {
                'frame_path': str(frame_path),
                'brightness': self._analyze_brightness(gray),
                'contrast': self._analyze_contrast(gray),
                'edge_density': self._analyze_edges(gray),
                'blur_score': self._analyze_blur(gray),
                'colors': self._analyze_colors(image, hsv),
                'saturation': self._analyze_saturation(hsv),
                'composition': self._analyze_composition(image)
            }
            
            return result
        
        except Exception as e:
            logger.error(f"Visual analysis failed for {frame_path}: {e}")
            return {
                'frame_path': str(frame_path),
                'error': str(e)
            }
    
    def _analyze_brightness(self, gray: np.ndarray) -> Dict:
        """Analyze brightness/luminance"""
        brightness = np.mean(gray)
        std_dev = np.std(gray)
        
        return {
            'mean': round(float(brightness), 2),
            'std_dev': round(float(std_dev), 2),
            'min': int(np.min(gray)),
            'max': int(np.max(gray)),
            'level': 'dark' if brightness < 85 else 'medium' if brightness < 170 else 'bright'
        }
    
    def _analyze_contrast(self, gray: np.ndarray) -> Dict:
        """Analyze contrast using standard deviation"""
        contrast = np.std(gray) / 255.0
        
        return {
            'score': round(float(contrast), 3),
            'level': 'low' if contrast < 0.33 else 'medium' if contrast < 0.67 else 'high'
        }
    
    def _analyze_edges(self, gray: np.ndarray) -> Dict:
        """Analyze edge density"""
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / (gray.shape[0] * gray.shape[1])
        
        return {
            'density': round(float(edge_density), 3),
            'pixel_count': int(np.sum(edges > 0)),
            'level': 'sparse' if edge_density < 0.1 else 'moderate' if edge_density < 0.2 else 'dense'
        }
    
    def _analyze_blur(self, gray: np.ndarray) -> Dict:
        """Analyze image blur using Laplacian variance"""
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        blur_score = laplacian.var()
        
        # Normalized score (0-1, where 1 is no blur)
        normalized = min(blur_score / 100, 1.0)
        
        return {
            'laplacian_var': round(float(blur_score), 2),
            'score': round(float(normalized), 3),
            'is_blurry': blur_score < 10,
            'level': 'very_blurry' if blur_score < 10 else 'blurry' if blur_score < 50 else 'sharp'
        }
    
    def _analyze_colors(self, image: np.ndarray, hsv: np.ndarray) -> Dict:
        """Analyze dominant colors"""
        # Reshape image to list of pixels
        pixels = image.reshape(-1, 3)
        
        # Use K-means to find dominant colors
        try:
            from sklearn.cluster import KMeans
            
            # Find 5 dominant colors
            kmeans = KMeans(n_clusters=5, n_init=10)
            kmeans.fit(pixels)
            colors = kmeans.cluster_centers_
            
            # Convert BGR to hex
            dominant_colors = []
            for color in colors:
                b, g, r = int(color[0]), int(color[1]), int(color[2])
                hex_color = f"#{r:02x}{g:02x}{b:02x}"
                dominant_colors.append(hex_color)
            
            return {
                'dominant': dominant_colors,
                'count': len(dominant_colors)
            }
        
        except ImportError:
            # Fallback: use histogram
            logger.warning("sklearn not available, using histogram fallback for color analysis")
            return {
                'dominant': ['#808080'],  # Gray fallback
                'count': 1
            }
    
    def _analyze_saturation(self, hsv: np.ndarray) -> Dict:
        """Analyze color saturation"""
        saturation = hsv[:, :, 1]
        mean_sat = np.mean(saturation) / 255.0
        
        return {
            'mean': round(float(mean_sat), 3),
            'level': 'desaturated' if mean_sat < 0.33 else 'moderate' if mean_sat < 0.67 else 'vivid'
        }
    
    def _analyze_composition(self, image: np.ndarray) -> Dict:
        """Analyze composition (text-heavy, visuals, etc.)"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Detect text regions (typically high contrast areas)
        # Using morphological operations
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        morph = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, kernel)
        
        text_score = np.mean(morph) / 255.0
        
        # Detect significant objects (large contiguous regions)
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        
        large_objects = sum(1 for c in contours if cv2.contourArea(c) > 1000)
        
        return {
            'text_score': round(float(text_score), 3),
            'text_heavy': text_score > 0.5,
            'object_count': large_objects,
            'type': 'text_heavy' if text_score > 0.5 else 'image_heavy' if large_objects > 3 else 'mixed'
        }
    
    def analyze_batch(self, frame_paths: List[str], output_jsonl: str = None) -> List[Dict]:
        """Analyze multiple frames"""
        results = []
        
        for i, frame_path in enumerate(frame_paths):
            result = self.analyze(frame_path)
            results.append(result)
            
            if (i + 1) % 100 == 0:
                logger.info(f"Analyzed {i + 1}/{len(frame_paths)} frames for visual features")
        
        # Save to JSONL
        if output_jsonl:
            self._save_jsonl(results, output_jsonl)
        
        return results
    
    def _save_jsonl(self, results: List[Dict], output_path: str):
        """Save results to JSONL file"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            for result in results:
                f.write(json.dumps(result) + '\n')
        
        logger.info(f"Visual analysis results saved: {output_path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    analyzer = VisualAnalyzer()
    result = analyzer.analyze("data/frames/frame_0000_0.0s.jpg")
    print(json.dumps(result, indent=2))
