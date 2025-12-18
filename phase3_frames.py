"""
Phase 3: Frame Extraction from Video
Extract frames at specified FPS with optimization
"""

import logging
import json
from pathlib import Path
from typing import Dict, List
import cv2
import numpy as np

logger = logging.getLogger(__name__)


class FrameExtractor:
    """Extract frames from video at specified FPS"""
    
    def __init__(self, output_dir: str = "data/frames", target_fps: float = 2.5):
        """Initialize frame extractor"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.target_fps = target_fps
        logger.info(f"FrameExtractor initialized: FPS={target_fps}, dir={self.output_dir}")
    
    def extract(self, video_path: str) -> Dict:
        """
        Extract frames from video
        
        Args:
            video_path: Path to video file
        
        Returns:
            Dict with frame info and metadata
        """
        try:
            video_path = Path(video_path)
            if not video_path.exists():
                raise FileNotFoundError(f"Video not found: {video_path}")
            
            logger.info(f"Extracting frames from: {video_path}")
            
            # Open video
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                raise RuntimeError("Failed to open video")
            
            # Get video properties
            original_fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            duration_sec = frame_count / original_fps
            
            logger.info(f"Video: {frame_count} frames @ {original_fps} FPS, "
                       f"{width}x{height}, duration={duration_sec:.1f}s")
            
            # Calculate frame interval
            frame_interval = int(original_fps / self.target_fps)
            
            # Extract frames
            frames_metadata = []
            frame_id = 0
            extracted_count = 0
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                current_frame_num = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
                
                # Extract at specified interval
                if current_frame_num % frame_interval == 0:
                    timestamp = current_frame_num / original_fps
                    
                    # Save frame
                    filename = f"frame_{frame_id:04d}_{timestamp:.1f}s.jpg"
                    filepath = self.output_dir / filename
                    
                    # Optimize JPEG quality
                    cv2.imwrite(str(filepath), frame, 
                               [cv2.IMWRITE_JPEG_QUALITY, 85])
                    
                    frames_metadata.append({
                        'frame_id': frame_id,
                        'timestamp_sec': timestamp,
                        'file_path': filename,
                        'file_size_bytes': filepath.stat().st_size,
                        'width': width,
                        'height': height
                    })
                    
                    extracted_count += 1
                    frame_id += 1
                    
                    if extracted_count % 100 == 0:
                        logger.debug(f"Extracted {extracted_count} frames...")
            
            cap.release()
            
            logger.info(f"Extraction complete: {extracted_count} frames extracted")
            
            # Save metadata
            self._save_frame_metadata(frames_metadata)
            
            return {
                'success': True,
                'frames_extracted': extracted_count,
                'output_dir': str(self.output_dir),
                'metadata': {
                    'original_fps': original_fps,
                    'target_fps': self.target_fps,
                    'frame_interval': frame_interval,
                    'total_frames_in_video': frame_count,
                    'duration_sec': duration_sec,
                    'frames_metadata': frames_metadata
                }
            }
        
        except Exception as e:
            logger.error(f"Frame extraction failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _save_frame_metadata(self, metadata: List[Dict]):
        """Save frame metadata to JSON"""
        metadata_path = self.output_dir / 'frames_metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        logger.info(f"Frame metadata saved: {metadata_path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    extractor = FrameExtractor(target_fps=2.5)
    result = extractor.extract("data/downloads/video.mp4")
    print(json.dumps(result, indent=2, default=str))
