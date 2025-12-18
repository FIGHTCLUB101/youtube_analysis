"""
Phase 1: Download YouTube Video
Complete with error handling, validation, and metadata extraction
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime
import subprocess

try:
    import yt_dlp
except ImportError:
    raise ImportError("Please install yt-dlp: pip install yt-dlp")


logger = logging.getLogger(__name__)


class VideoDownloader:
    """Download YouTube videos with error handling and validation"""
    
    def __init__(self, output_dir: str = "data/downloads"):
        """Initialize downloader with output directory"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"VideoDownloader initialized: {self.output_dir}")
    
    def download(self, url: str, filename: Optional[str] = None) -> Dict:
        """
        Download YouTube video
        
        Args:
            url: YouTube URL
            filename: Optional custom filename
        
        Returns:
            Dict with video info and file path
        """
        try:
            logger.info(f"Starting download: {url}")
            
            # Validate URL
            if not self._validate_url(url):
                raise ValueError(f"Invalid YouTube URL: {url}")
            
            # Prepare yt-dlp options
            ydl_opts = {
                'format': 'best[ext=mp4]',
                'outtmpl': str(self.output_dir / '%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
                'progress_hooks': [self._progress_hook],
            }
            
            # Download
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                video_path = Path(ydl.prepare_filename(info))
            
            logger.info(f"Download complete: {video_path}")
            
            # Validate downloaded file
            if not self._validate_video_file(video_path):
                raise FileNotFoundError(f"Video file validation failed: {video_path}")
            
            # Get metadata
            metadata = self._extract_metadata(info, video_path)
            
            # Save metadata
            self._save_metadata(metadata)
            
            return {
                'success': True,
                'file_path': str(video_path),
                'metadata': metadata
            }
        
        except Exception as e:
            logger.error(f"Download failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _validate_url(self, url: str) -> bool:
        """Validate YouTube URL format"""
        youtube_patterns = [
            'youtube.com',
            'youtu.be',
            'youtube-nocookie.com'
        ]
        return any(pattern in url for pattern in youtube_patterns)
    
    def _progress_hook(self, d: Dict):
        """Handle download progress"""
        if d['status'] == 'downloading':
            percent = d.get('_percent_str', 'N/A')
            speed = d.get('_speed_str', 'N/A')
            logger.debug(f"Download progress: {percent} @ {speed}")
        elif d['status'] == 'finished':
            logger.info("Download finished, now converting...")
    
    def _validate_video_file(self, file_path: Path) -> bool:
        """Validate downloaded video file"""
        if not file_path.exists():
            return False
        
        # Check file size (at least 1MB)
        file_size = file_path.stat().st_size
        if file_size < 1_000_000:
            logger.warning(f"Small video file: {file_size} bytes")
            return False
        
        return True
    
    def _extract_metadata(self, info: Dict, file_path: Path) -> Dict:
        """Extract and organize video metadata"""
        return {
            'title': info.get('title', 'Unknown'),
            'uploader': info.get('uploader', 'Unknown'),
            'duration_sec': info.get('duration', 0),
            'views': info.get('view_count', 0),
            'url': info.get('webpage_url', ''),
            'file_path': str(file_path),
            'file_size_bytes': file_path.stat().st_size,
            'download_date': datetime.now().isoformat(),
            'width': info.get('width', 0),
            'height': info.get('height', 0),
            'fps': info.get('fps', 30),
        }
    
    def _save_metadata(self, metadata: Dict):
        """Save metadata to JSON file"""
        metadata_path = self.output_dir / 'metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        logger.info(f"Metadata saved: {metadata_path}")


# Example usage
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    downloader = VideoDownloader()
    result = downloader.download("https://youtube.com/watch?v=...")
    print(json.dumps(result, indent=2))
