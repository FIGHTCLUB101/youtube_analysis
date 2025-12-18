"""
Phase 4C: Object Detection using YOLOv8 Nano
Detects 80+ object classes optimized for CPU
"""

import logging
import json
from pathlib import Path
from typing import Dict, List
import numpy as np

logger = logging.getLogger(__name__)

# Global model cache
_yolo_model = None


class ObjectDetector:
    """Detect objects using YOLOv8 nano model"""
    
    def __init__(self, output_dir: str = "data/analysis", confidence_threshold: float = 0.5):
        """Initialize object detector"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.confidence_threshold = confidence_threshold
        self.yolo_model = None
        logger.info(f"ObjectDetector initialized (threshold: {confidence_threshold})")
    
    def _get_model(self):
        """Lazy load YOLOv8 nano model"""
        global _yolo_model
        
        if _yolo_model is None:
            try:
                from ultralytics import YOLO
                logger.info("Loading YOLOv8 nano model...")
                _yolo_model = YOLO('yolov8n.pt')
                logger.info("YOLOv8 nano model loaded")
            except ImportError:
                raise ImportError("Install ultralytics: pip install ultralytics")
        
        self.yolo_model = _yolo_model
        return self.yolo_model
    
    def detect(self, frame_path: str) -> Dict:
        """
        Detect objects in frame
        
        Args:
            frame_path: Path to frame image
        
        Returns:
            Dict with detected objects
        """
        try:
            frame_path = Path(frame_path)
            if not frame_path.exists():
                raise FileNotFoundError(f"Frame not found: {frame_path}")
            
            logger.debug(f"Detecting objects in: {frame_path.name}")
            
            # Get model
            model = self._get_model()
            
            # Run detection
            results = model(str(frame_path), conf=self.confidence_threshold, verbose=False)
            
            objects = []
            
            for result in results:
                boxes = result.boxes
                im_array = result.orig_img
                
                for box in boxes:
                    class_id = int(box.cls[0])
                    class_name = model.names[class_id]
                    confidence = float(box.conf[0])
                    
                    # Get bounding box coordinates
                    bbox = box.xyxy[0].cpu().numpy()
                    x1, y1, x2, y2 = bbox
                    width = x2 - x1
                    height = y2 - y1
                    
                    # Calculate area percentage
                    area_percent = (width * height) / (im_array.shape[0] * im_array.shape[1]) * 100
                    
                    objects.append({
                        'class': class_name,
                        'class_id': class_id,
                        'confidence': confidence,
                        'bbox': [int(x1), int(y1), int(x2), int(y2)],
                        'width': int(width),
                        'height': int(height),
                        'area_percent': round(area_percent, 2)
                    })
            
            # Sort by confidence
            objects = sorted(objects, key=lambda x: x['confidence'], reverse=True)
            
            result = {
                'frame_path': str(frame_path),
                'objects_detected': len(objects) > 0,
                'object_count': len(objects),
                'objects': objects,
                'unique_classes': len(set(obj['class'] for obj in objects))
            }
            
            return result
        
        except Exception as e:
            logger.error(f"Object detection failed for {frame_path}: {e}")
            return {
                'frame_path': str(frame_path),
                'objects_detected': False,
                'error': str(e)
            }
    
    def detect_batch(self, frame_paths: List[str], output_jsonl: str = None) -> List[Dict]:
        """Detect objects in multiple frames"""
        results = []
        
        for i, frame_path in enumerate(frame_paths):
            result = self.detect(frame_path)
            results.append(result)
            
            if (i + 1) % 50 == 0:
                logger.info(f"Processed {i + 1}/{len(frame_paths)} frames for object detection")
        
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
        
        logger.info(f"Object detection results saved: {output_path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    detector = ObjectDetector()
    result = detector.detect("data/frames/frame_0000_0.0s.jpg")
    print(json.dumps(result, indent=2))
