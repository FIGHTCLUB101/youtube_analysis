"""
Phase 4B: Chart Detection - Hybrid OpenCV + YOLOv8 Approach
Combines fast OpenCV baseline with accurate YOLOv8 detection
"""

import logging
import json
from pathlib import Path
from typing import Dict, List
import cv2
import numpy as np

logger = logging.getLogger(__name__)

# Global model cache
_yolo_model = None


class ChartDetector:
    """Detect charts using hybrid OpenCV + YOLOv8 approach"""
    
    def __init__(self, output_dir: str = "data/analysis", use_yolo: bool = True):
        """Initialize chart detector"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.use_yolo = use_yolo
        self.yolo_model = None
        logger.info(f"ChartDetector initialized (YOLO: {use_yolo})")
    
    def _get_yolo_model(self):
        """Lazy load YOLOv8 model"""
        global _yolo_model
        
        if _yolo_model is None:
            try:
                from ultralytics import YOLO
                logger.info("Loading YOLOv8 nano model...")
                _yolo_model = YOLO('yolov8n.pt')
                logger.info("YOLOv8 model loaded")
            except ImportError:
                raise ImportError("Install ultralytics: pip install ultralytics")
        
        self.yolo_model = _yolo_model
        return self.yolo_model
    
    def detect(self, frame_path: str) -> Dict:
        """
        Detect charts in frame using hybrid approach
        
        Args:
            frame_path: Path to frame image
        
        Returns:
            Dict with chart detection results
        """
        try:
            frame_path = Path(frame_path)
            if not frame_path.exists():
                raise FileNotFoundError(f"Frame not found: {frame_path}")
            
            logger.debug(f"Detecting charts in: {frame_path.name}")
            
            # Read frame
            image = cv2.imread(str(frame_path))
            if image is None:
                raise ValueError(f"Failed to read image: {frame_path}")
            
            # Phase 1: OpenCV rule-based detection (fast baseline)
            opencv_results = self._opencv_detection(image)
            
            # Phase 2: YOLOv8 detection (accurate)
            yolo_results = {}
            if self.use_yolo:
                yolo_results = self._yolo_detection(image)
            
            # Phase 3: Merge results
            merged = self._merge_results(opencv_results, yolo_results)
            
            result = {
                'frame_path': str(frame_path),
                'detected': merged['detected'],
                'chart_count': merged['count'],
                'confidence': merged['confidence'],
                'charts': merged['charts'],
                'methods_used': ['opencv', 'yolo'] if self.use_yolo else ['opencv']
            }
            
            return result
        
        except Exception as e:
            logger.error(f"Chart detection failed for {frame_path}: {e}")
            return {
                'frame_path': str(frame_path),
                'detected': False,
                'error': str(e)
            }
    
    def _opencv_detection(self, image: np.ndarray) -> Dict:
        """
        Detect charts using OpenCV (fast, rule-based)
        
        Looks for:
        - Grid patterns (tables/charts)
        - Line patterns (line charts, bar outlines)
        - Shape patterns (pie charts)
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Edge detection
            edges = cv2.Canny(gray, 50, 150)
            
            # Find contours
            contours, _ = cv2.findContours(
                edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE
            )
            
            charts = []
            
            for contour in contours:
                area = cv2.contourArea(contour)
                
                # Filter by size (likely chart area)
                if area < 5000:  # Too small
                    continue
                
                # Get bounding box
                x, y, w, h = cv2.boundingRect(contour)
                
                # Analyze content
                roi = gray[y:y+h, x:x+w]
                
                # Calculate characteristics
                hist = cv2.calcHist([roi], [0], None, [256], [0, 256])
                edge_density = np.sum(roi > 100) / (w * h)
                
                # Detect chart type based on patterns
                chart_type = self._classify_chart_opencv(roi, edge_density)
                
                if chart_type != 'none':
                    charts.append({
                        'type': chart_type,
                        'bbox': [int(x), int(y), int(w), int(h)],
                        'confidence': 0.7,
                        'area_percent': (area / (image.shape[0] * image.shape[1])) * 100
                    })
            
            return {
                'detected': len(charts) > 0,
                'count': len(charts),
                'charts': charts,
                'confidence': 0.7 if charts else 0
            }
        
        except Exception as e:
            logger.error(f"OpenCV detection error: {e}")
            return {'detected': False, 'count': 0, 'charts': [], 'confidence': 0}
    
    def _yolo_detection(self, image: np.ndarray) -> Dict:
        """
        Detect charts using YOLOv8 (accurate, slower)
        """
        try:
            model = self._get_yolo_model()
            
            # Run detection
            results = model(image, conf=0.5, verbose=False)
            
            charts = []
            
            for result in results:
                boxes = result.boxes
                
                for box in boxes:
                    # Get class name
                    class_name = model.names[int(box.cls[0])]
                    
                    # Filter for chart-related classes
                    if 'chart' in class_name.lower() or 'graph' in class_name.lower():
                        conf = float(box.conf[0])
                        bbox = box.xyxy[0].cpu().numpy()
                        
                        charts.append({
                            'type': class_name,
                            'bbox': bbox.tolist(),
                            'confidence': conf
                        })
            
            return {
                'detected': len(charts) > 0,
                'count': len(charts),
                'charts': charts,
                'confidence': np.mean([c['confidence'] for c in charts]) if charts else 0
            }
        
        except Exception as e:
            logger.error(f"YOLOv8 detection error: {e}")
            return {'detected': False, 'count': 0, 'charts': [], 'confidence': 0}
    
    def _classify_chart_opencv(self, roi: np.ndarray, edge_density: float) -> str:
        """Classify chart type based on visual characteristics"""
        
        # Grid pattern detection (for tables/bar charts)
        if edge_density > 0.15:
            # Count vertical and horizontal lines
            edges = cv2.Canny(roi, 50, 150)
            
            h_lines = np.sum(np.sum(edges, axis=1) > roi.shape[1] * 0.5)
            v_lines = np.sum(np.sum(edges, axis=0) > roi.shape[0] * 0.5)
            
            if h_lines > 3 and v_lines > 3:
                return 'bar_chart'
            elif h_lines > 3:
                return 'line_chart'
        
        # Circular pattern detection (for pie charts)
        if roi.shape[0] == roi.shape[1]:  # Square region
            circles = cv2.HoughCircles(
                roi, cv2.HOUGH_GRADIENT, 1, 50,
                param1=50, param2=30, minRadius=10, maxRadius=100
            )
            if circles is not None:
                return 'pie_chart'
        
        return 'none'
    
    def _merge_results(self, opencv: Dict, yolo: Dict) -> Dict:
        """Merge OpenCV and YOLOv8 results"""
        
        all_charts = opencv['charts'].copy()
        
        if yolo.get('charts'):
            all_charts.extend(yolo['charts'])
        
        # Deduplicate overlapping detections
        all_charts = self._deduplicate(all_charts)
        
        return {
            'detected': len(all_charts) > 0,
            'count': len(all_charts),
            'charts': all_charts,
            'confidence': np.mean([c['confidence'] for c in all_charts]) if all_charts else 0
        }
    
    def _deduplicate(self, charts: List[Dict]) -> List[Dict]:
        """Remove duplicate/overlapping chart detections"""
        if not charts:
            return []
        
        # Simple deduplication by bbox overlap
        unique = []
        for chart in charts:
            is_duplicate = False
            for existing in unique:
                if self._boxes_overlap(chart['bbox'], existing['bbox']):
                    # Keep the one with higher confidence
                    if chart['confidence'] > existing['confidence']:
                        unique.remove(existing)
                    else:
                        is_duplicate = True
                        break
            
            if not is_duplicate:
                unique.append(chart)
        
        return unique
    
    def _boxes_overlap(self, box1: List, box2: List, threshold: float = 0.5) -> bool:
        """Check if two bounding boxes overlap"""
        x1, y1, w1, h1 = box1
        x2, y2, w2, h2 = box2
        
        # Calculate intersection
        xi1 = max(x1, x2)
        yi1 = max(y1, y2)
        xi2 = min(x1 + w1, x2 + w2)
        yi2 = min(y1 + h1, y2 + h2)
        
        if xi2 < xi1 or yi2 < yi1:
            return False
        
        inter_area = (xi2 - xi1) * (yi2 - yi1)
        box1_area = w1 * h1
        box2_area = w2 * h2
        union_area = box1_area + box2_area - inter_area
        
        iou = inter_area / union_area
        return iou > threshold
    
    def detect_batch(self, frame_paths: List[str], output_jsonl: str = None) -> List[Dict]:
        """Detect charts in multiple frames"""
        results = []
        
        for i, frame_path in enumerate(frame_paths):
            result = self.detect(frame_path)
            results.append(result)
            
            if (i + 1) % 50 == 0:
                logger.info(f"Processed {i + 1}/{len(frame_paths)} frames for chart detection")
        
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
        
        logger.info(f"Chart detection results saved: {output_path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    detector = ChartDetector()
    result = detector.detect("data/frames/frame_0000_0.0s.jpg")
    print(json.dumps(result, indent=2))
