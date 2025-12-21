# """
# Phase 1: Download YouTube Video
# Complete with error handling, validation, and metadata extraction
# """

# import os
# import json
# import logging
# from pathlib import Path
# from typing import Dict, Optional
# from datetime import datetime
# import subprocess

# try:
#     import yt_dlp
# except ImportError:
#     raise ImportError("Please install yt-dlp: pip install yt-dlp")


# logger = logging.getLogger(__name__)


# class VideoDownloader:
#     """Download YouTube videos with error handling and validation"""
    
#     def __init__(self, output_dir: str = "data/downloads"):
#         """Initialize downloader with output directory"""
#         self.output_dir = Path(output_dir)
#         self.output_dir.mkdir(parents=True, exist_ok=True)
#         logger.info(f"VideoDownloader initialized: {self.output_dir}")
    
#     def download(self, url: str, filename: Optional[str] = None) -> Dict:
#         """
#         Download YouTube video
        
#         Args:
#             url: YouTube URL
#             filename: Optional custom filename
        
#         Returns:
#             Dict with video info and file path
#         """
#         try:
#             logger.info(f"Starting download: {url}")
            
#             # Validate URL
#             if not self._validate_url(url):
#                 raise ValueError(f"Invalid YouTube URL: {url}")
            
#             # Prepare yt-dlp options
#             ydl_opts = {
#                 'format': 'best[ext=mp4]',
#                 'outtmpl': str(self.output_dir / '%(title)s.%(ext)s'),
#                 'quiet': False,
#                 'no_warnings': False,
#                 'progress_hooks': [self._progress_hook],
#             }
            
#             # Download
#             with yt_dlp.YoutubeDL(ydl_opts) as ydl:
#                 info = ydl.extract_info(url, download=True)
#                 video_path = Path(ydl.prepare_filename(info))
            
#             logger.info(f"Download complete: {video_path}")
            
#             # Validate downloaded file
#             if not self._validate_video_file(video_path):
#                 raise FileNotFoundError(f"Video file validation failed: {video_path}")
            
#             # Get metadata
#             metadata = self._extract_metadata(info, video_path)
            
#             # Save metadata
#             self._save_metadata(metadata)
            
#             return {
#                 'success': True,
#                 'file_path': str(video_path),
#                 'metadata': metadata
#             }
        
#         except Exception as e:
#             logger.error(f"Download failed: {e}")
#             return {
#                 'success': False,
#                 'error': str(e)
#             }
    
#     def _validate_url(self, url: str) -> bool:
#         """Validate YouTube URL format"""
#         youtube_patterns = [
#             'youtube.com',
#             'youtu.be',
#             'youtube-nocookie.com'
#         ]
#         return any(pattern in url for pattern in youtube_patterns)
    
#     def _progress_hook(self, d: Dict):
#         """Handle download progress"""
#         if d['status'] == 'downloading':
#             percent = d.get('_percent_str', 'N/A')
#             speed = d.get('_speed_str', 'N/A')
#             logger.debug(f"Download progress: {percent} @ {speed}")
#         elif d['status'] == 'finished':
#             logger.info("Download finished, now converting...")
    
#     def _validate_video_file(self, file_path: Path) -> bool:
#         """Validate downloaded video file"""
#         if not file_path.exists():
#             return False
        
#         # Check file size (at least 1MB)
#         file_size = file_path.stat().st_size
#         if file_size < 1_000_000:
#             logger.warning(f"Small video file: {file_size} bytes")
#             return False
        
#         return True
    
#     def _extract_metadata(self, info: Dict, file_path: Path) -> Dict:
#         """Extract and organize video metadata"""
#         return {
#             'title': info.get('title', 'Unknown'),
#             'uploader': info.get('uploader', 'Unknown'),
#             'duration_sec': info.get('duration', 0),
#             'views': info.get('view_count', 0),
#             'url': info.get('webpage_url', ''),
#             'file_path': str(file_path),
#             'file_size_bytes': file_path.stat().st_size,
#             'download_date': datetime.now().isoformat(),
#             'width': info.get('width', 0),
#             'height': info.get('height', 0),
#             'fps': info.get('fps', 30),
#         }
    
#     def _save_metadata(self, metadata: Dict):
#         """Save metadata to JSON file"""
#         metadata_path = self.output_dir / 'metadata.json'
#         with open(metadata_path, 'w') as f:
#             json.dump(metadata, f, indent=2)
#         logger.info(f"Metadata saved: {metadata_path}")


# # Example usage
# if __name__ == "__main__":
#     logging.basicConfig(
#         level=logging.INFO,
#         format='%(asctime)s - %(levelname)s - %(message)s'
#     )
    
#     downloader = VideoDownloader()
#     result = downloader.download("https://youtube.com/watch?v=...")
#     print(json.dumps(result, indent=2))



"""
Phase 1: Download YouTube Video
Complete with error handling, validation, cookie support, and fallback options
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime
import subprocess
import time
import random

try:
    import yt_dlp
except ImportError:
    raise ImportError("Please install yt-dlp: pip install yt-dlp")


logger = logging.getLogger(__name__)


class VideoDownloader:
    """Download YouTube videos with authentication handling and fallback options"""
    
    def __init__(self, output_dir: str = "data/downloads", use_cookies: bool = True):
        """Initialize downloader with output directory and cookie settings"""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.use_cookies = use_cookies
        self.retry_attempts = 3
        self.retry_delay = 5
        logger.info(f"VideoDownloader initialized: {self.output_dir}")
    
    def download(self, url: str, filename: Optional[str] = None) -> Dict:
        """
        Download YouTube video with multiple strategies
        
        Args:
            url: YouTube URL
            filename: Optional custom filename
        
        Returns:
            Dict with video info and file path
        """
        # Try multiple download strategies
        strategies = [
            ("cookies_browser", self._download_with_browser_cookies),
            ("user_agent", self._download_with_user_agent),
            ("alternative_format", self._download_alternative_format),
            ("basic", self._download_basic)
        ]
        
        last_error = None
        
        for strategy_name, strategy_func in strategies:
            logger.info(f"Attempting download with strategy: {strategy_name}")
            
            for attempt in range(self.retry_attempts):
                try:
                    result = strategy_func(url, filename)
                    if result.get('success'):
                        logger.info(f"Successfully downloaded using {strategy_name} strategy")
                        return result
                    last_error = result.get('error')
                    
                except Exception as e:
                    last_error = str(e)
                    logger.warning(f"Strategy {strategy_name} attempt {attempt + 1} failed: {e}")
                
                if attempt < self.retry_attempts - 1:
                    wait_time = self.retry_delay * (attempt + 1) + random.uniform(0, 3)
                    logger.info(f"Waiting {wait_time:.1f} seconds before retry...")
                    time.sleep(wait_time)
        
        # All strategies failed
        logger.error(f"All download strategies failed. Last error: {last_error}")
        return {
            'success': False,
            'error': f"All download attempts failed. Last error: {last_error}"
        }
    
    def _download_with_browser_cookies(self, url: str, filename: Optional[str] = None) -> Dict:
        """Download using browser cookies for authentication"""
        try:
            logger.info("Attempting download with browser cookies...")
            
            # Prepare yt-dlp options with cookie extraction
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': str(self.output_dir / '%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
                'cookiesfrombrowser': ('chrome',),  # Try Chrome first
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'progress_hooks': [self._progress_hook],
                'retries': 3,
                'fragment_retries': 3,
                'extractor_retries': 3,
                'file_access_retries': 3,
                'nocheckcertificate': True,
                'ignoreerrors': False,
                'age_limit': None,
                'geo_bypass': True,
            }
            
            return self._execute_download(url, ydl_opts)
            
        except Exception as e:
            # If Chrome fails, try Firefox
            if "chrome" in str(e).lower():
                logger.info("Chrome cookies failed, trying Firefox...")
                ydl_opts['cookiesfrombrowser'] = ('firefox',)
                try:
                    return self._execute_download(url, ydl_opts)
                except:
                    pass
            
            # If Firefox fails, try Edge
            if "firefox" in str(e).lower() or "chrome" in str(e).lower():
                logger.info("Firefox cookies failed, trying Edge...")
                ydl_opts['cookiesfrombrowser'] = ('edge',)
                try:
                    return self._execute_download(url, ydl_opts)
                except:
                    pass
            
            return {'success': False, 'error': str(e)}
    
    def _download_with_user_agent(self, url: str, filename: Optional[str] = None) -> Dict:
        """Download with custom user agent and headers"""
        try:
            logger.info("Attempting download with custom user agent...")
            
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': str(self.output_dir / '%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
                'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'referer': 'https://www.youtube.com/',
                'headers': {
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-us,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'DNT': '1',
                },
                'progress_hooks': [self._progress_hook],
                'geo_bypass': True,
                'nocheckcertificate': True,
                'extract_flat': False,
                'simulate': False,
            }
            
            return self._execute_download(url, ydl_opts)
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _download_alternative_format(self, url: str, filename: Optional[str] = None) -> Dict:
        """Try downloading with alternative format selection"""
        try:
            logger.info("Attempting download with alternative format...")
            
            ydl_opts = {
                # Try to get any working format, not just the best
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
                'outtmpl': str(self.output_dir / '%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
                'progress_hooks': [self._progress_hook],
                'merge_output_format': 'mp4',
                'postprocessors': [{
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': 'mp4',
                }],
                'prefer_ffmpeg': True,
                'keepvideo': False,
                'geo_bypass': True,
            }
            
            return self._execute_download(url, ydl_opts)
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _download_basic(self, url: str, filename: Optional[str] = None) -> Dict:
        """Basic download attempt with minimal options"""
        try:
            logger.info("Attempting basic download...")
            
            ydl_opts = {
                'format': 'best',
                'outtmpl': str(self.output_dir / '%(title)s.%(ext)s'),
                'quiet': True,
                'no_warnings': True,
                'progress_hooks': [self._progress_hook],
            }
            
            return self._execute_download(url, ydl_opts)
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _execute_download(self, url: str, ydl_opts: Dict) -> Dict:
        """Execute the actual download with given options"""
        try:
            # Validate URL
            if not self._validate_url(url):
                raise ValueError(f"Invalid YouTube URL: {url}")
            
            # Download
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Extract info first
                info = ydl.extract_info(url, download=True)
                
                # Get the actual filename
                video_path = Path(ydl.prepare_filename(info))
                
                # Check if file has different extension (after postprocessing)
                if not video_path.exists():
                    # Try with .mp4 extension
                    video_path_mp4 = video_path.with_suffix('.mp4')
                    if video_path_mp4.exists():
                        video_path = video_path_mp4
                    else:
                        # Search for any video file with similar name
                        pattern = video_path.stem + '.*'
                        matching_files = list(self.output_dir.glob(pattern))
                        if matching_files:
                            video_path = matching_files[0]
            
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
            logger.error(f"Download execution failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def _validate_url(self, url: str) -> bool:
        """Validate YouTube URL format"""
        youtube_patterns = [
            'youtube.com/watch',
            'youtu.be/',
            'youtube.com/embed/',
            'youtube-nocookie.com',
            'm.youtube.com'
        ]
        return any(pattern in url.lower() for pattern in youtube_patterns)
    
    def _progress_hook(self, d: Dict):
        """Handle download progress"""
        if d['status'] == 'downloading':
            percent = d.get('_percent_str', 'N/A')
            speed = d.get('_speed_str', 'N/A')
            eta = d.get('_eta_str', 'N/A')
            
            # Only log every 10% to reduce noise
            if '_percent_str' in d:
                try:
                    percent_val = float(d['_percent_str'].strip('%'))
                    if int(percent_val) % 10 == 0:
                        logger.info(f"Download progress: {percent} | Speed: {speed} | ETA: {eta}")
                except:
                    pass
                    
        elif d['status'] == 'finished':
            logger.info("Download finished, processing...")
    
    def _validate_video_file(self, file_path: Path) -> bool:
        """Validate downloaded video file"""
        if not file_path.exists():
            logger.error(f"File does not exist: {file_path}")
            return False
        
        # Check file size (at least 100KB)
        file_size = file_path.stat().st_size
        if file_size < 100_000:
            logger.warning(f"Video file too small: {file_size} bytes")
            return False
        
        logger.info(f"Video file validated: {file_size / 1_000_000:.1f} MB")
        return True
    
    def _extract_metadata(self, info: Dict, file_path: Path) -> Dict:
        """Extract and organize video metadata"""
        return {
            'title': info.get('title', 'Unknown'),
            'uploader': info.get('uploader', 'Unknown'),
            'channel': info.get('channel', info.get('uploader', 'Unknown')),
            'duration_sec': info.get('duration', 0),
            'views': info.get('view_count', 0),
            'likes': info.get('like_count', 0),
            'upload_date': info.get('upload_date', ''),
            'description': info.get('description', '')[:500],  # First 500 chars
            'url': info.get('webpage_url', ''),
            'video_id': info.get('id', ''),
            'file_path': str(file_path),
            'file_size_bytes': file_path.stat().st_size,
            'download_date': datetime.now().isoformat(),
            'width': info.get('width', 0),
            'height': info.get('height', 0),
            'fps': info.get('fps', 30),
            'format': info.get('format', 'Unknown'),
            'ext': info.get('ext', file_path.suffix),
        }
    
    def _save_metadata(self, metadata: Dict):
        """Save metadata to JSON file"""
        metadata_path = self.output_dir / 'video_metadata.json'
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        logger.info(f"Metadata saved: {metadata_path}")
    
    def download_with_fallback_url(self, url: str) -> Dict:
        """Try alternative video if main URL fails"""
        # List of test videos that usually work
        fallback_urls = [
            "https://www.youtube.com/watch?v=aqz-KE-bpKQ",  # Big Buck Bunny
            "https://www.youtube.com/watch?v=om4AE5El9oE",  # Test video
            "https://www.youtube.com/watch?v=2Vv-BfVoq4g",  # Sample video
        ]
        
        # Try the provided URL first
        result = self.download(url)
        if result.get('success'):
            return result
        
        logger.warning(f"Primary URL failed, trying fallback videos...")
        
        # Try fallback URLs
        for fallback in fallback_urls:
            if fallback != url:  # Don't retry the same URL
                logger.info(f"Trying fallback: {fallback}")
                result = self.download(fallback)
                if result.get('success'):
                    logger.info("Successfully downloaded fallback video")
                    return result
        
        return {
            'success': False,
            'error': 'All download attempts including fallbacks failed'
        }


# Alternative downloader using youtube-dl command line as fallback
class CommandLineDownloader:
    """Fallback downloader using command line tools"""
    
    @staticmethod
    def download_with_cli(url: str, output_dir: str = "data/downloads") -> Dict:
        """Download using yt-dlp command line interface"""
        try:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            output_template = str(output_dir / "%(title)s.%(ext)s")
            
            # Build command
            cmd = [
                'yt-dlp',
                '--cookies-from-browser', 'chrome',
                '-f', 'best[ext=mp4]/best',
                '-o', output_template,
                '--no-check-certificate',
                '--user-agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                url
            ]
            
            logger.info(f"Running command: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                # Find the downloaded file
                video_files = list(output_dir.glob("*.mp4")) + list(output_dir.glob("*.webm"))
                if video_files:
                    # Get the most recent file
                    video_path = max(video_files, key=lambda p: p.stat().st_mtime)
                    return {
                        'success': True,
                        'file_path': str(video_path),
                        'metadata': {
                            'title': video_path.stem,
                            'file_size_bytes': video_path.stat().st_size,
                            'download_date': datetime.now().isoformat()
                        }
                    }
            
            return {
                'success': False,
                'error': result.stderr
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Test download
    downloader = VideoDownloader(use_cookies=True)
    
    # Try with a test video
    test_url = input("Enter YouTube URL (or press Enter for test video): ").strip()
    if not test_url:
        test_url = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
    
    print(f"\nDownloading: {test_url}")
    result = downloader.download(test_url)
    
    if result['success']:
        print(f"\n✓ Success! Video saved to: {result['file_path']}")
        print(f"Metadata: {json.dumps(result['metadata'], indent=2)}")
    else:
        print(f"\n✗ Download failed: {result['error']}")
        
        # Try command line fallback
        print("\nTrying command line fallback...")
        cli_result = CommandLineDownloader.download_with_cli(test_url)
        if cli_result['success']:
            print(f"✓ CLI download successful: {cli_result['file_path']}")
        else:
            print(f"✗ CLI also failed: {cli_result['error']}")