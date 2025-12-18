"""
Phase 2: Audio Extraction from Video
Extract audio using FFmpeg with optimization
"""

import logging
import subprocess
from pathlib import Path
from typing import Dict
import json

logger = logging.getLogger(__name__)


class AudioExtractor:
    """Extract audio from video files using FFmpeg"""
    
    def __init__(self, output_dir: str = "data/downloads"):
        """Initialize audio extractor"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"AudioExtractor initialized: {self.output_dir}")
    
    def extract(self, video_path: str) -> Dict:
        """
        Extract audio from video
        
        Args:
            video_path: Path to video file
        
        Returns:
            Dict with audio file path and metadata
        """
        try:
            video_path = Path(video_path)
            
            if not video_path.exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            
            logger.info(f"Extracting audio from: {video_path}")
            
            # Build a sanitized output audio filename
            stem = video_path.stem
            safe_stem = self._sanitize_filename(stem)
            audio_filename = f"{safe_stem}_audio.wav"
            audio_path = self.output_dir / audio_filename
            
            # FFmpeg command
            cmd = [
                'ffmpeg',
                '-i', str(video_path),
                '-q:a', '9',                    # Quality (0-9, lower is better)
                '-n',                            # Don't overwrite
                '-acodec', 'libmp3lame',        # MP3 codec
                '-ab', '192k',                   # Bitrate
                '-ar', '16000',                  # Sample rate (16kHz for Whisper)
                '-ac', '1',                      # Mono (1 channel)
                str(audio_path)
            ]
            
            # Execute
            logger.debug(f"Running: {' '.join(cmd)}")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False
            )
            
            if result.returncode != 0:
                raise RuntimeError(f"FFmpeg error: {result.stderr}")
            
            if not audio_path.exists():
                raise FileNotFoundError(f"Audio extraction failed")
            
            logger.info(f"Audio extracted: {audio_path}")
            
            # Get audio stats
            stats = self._get_audio_stats(audio_path)
            
            return {
                'success': True,
                'file_path': str(audio_path),
                'stats': stats
            }
        
        except Exception as e:
            logger.error(f"Audio extraction failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _sanitize_filename(self, name: str, max_length: int = 200) -> str:
        """Sanitize a string to be safe as a filename."""
        import re
        import unicodedata

        # Normalize and remove non-printable/control characters
        name = unicodedata.normalize('NFKD', name)
        name = ''.join(ch for ch in name if ch.isprintable())

        # Replace forbidden filesystem characters with underscore
        name = re.sub(r'[<>:\"/\\|?*\n\r\t]+', '_', name)

        # Collapse whitespace and trim trailing dots/spaces
        name = re.sub(r'\s+', ' ', name).strip().strip('.')

        # Truncate to max length
        if len(name) > max_length:
            name = name[:max_length]

        # Fallback if name becomes empty
        if not name:
            name = 'file'

        return name

    def _get_audio_stats(self, audio_path: Path) -> Dict:
        """Get audio file statistics using FFmpeg"""
        try:
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-show_format',
                '-show_streams',
                '-of', 'json',
                str(audio_path)
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            data = json.loads(result.stdout)
            format_info = data.get('format', {})
            streams = data.get('streams', [])
            
            stats = {
                'file_size_bytes': int(format_info.get('size', 0)),
                'duration_sec': float(format_info.get('duration', 0)),
                'bit_rate': int(format_info.get('bit_rate', 0)),
                'sample_rate': int(streams[0].get('sample_rate', 0)) if streams else 0,
                'channels': int(streams[0].get('channels', 0)) if streams else 0,
            }
            
            return stats
        
        except Exception as e:
            logger.error(f"Failed to get audio stats: {e}")
            return {}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    extractor = AudioExtractor()
    result = extractor.extract("data/downloads/video.mp4")
    print(json.dumps(result, indent=2))
