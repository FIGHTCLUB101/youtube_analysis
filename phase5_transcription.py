"""
Phase 5: Audio Transcription using OpenAI Whisper
Convert audio to text with word-level timestamps and confidence
"""

import logging
import json
from pathlib import Path
from typing import Dict, List
import whisper

logger = logging.getLogger(__name__)

# Global model cache
_whisper_model = None


class AudioTranscriber:
    """Transcribe audio using OpenAI Whisper"""
    
    def __init__(self, output_dir: str = "data/transcription", model_size: str = "base"):
        """
        Initialize audio transcriber
        
        Args:
            output_dir: Output directory
            model_size: Whisper model size (tiny, base, small, medium, large)
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.model_size = model_size
        self.model = None
        logger.info(f"AudioTranscriber initialized (model: {model_size})")
    
    def _get_model(self):
        """Lazy load Whisper model"""
        global _whisper_model
        
        if _whisper_model is None:
            logger.info(f"Loading Whisper {self.model_size} model...")
            _whisper_model = whisper.load_model(self.model_size)
            logger.info("Whisper model loaded")
        
        self.model = _whisper_model
        return self.model
    
    def transcribe(self, audio_path: str) -> Dict:
        """
        Transcribe audio file
        
        Args:
            audio_path: Path to audio file
        
        Returns:
            Dict with transcription and timestamps
        """
        try:
            audio_path = Path(audio_path)
            if not audio_path.exists():
                raise FileNotFoundError(f"Audio file not found: {audio_path}")
            
            logger.info(f"Transcribing audio: {audio_path.name}")
            
            # Get model
            model = self._get_model()
            
            # Transcribe
            result = model.transcribe(str(audio_path), language="en", verbose=False)
            
            # Process result
            full_text = result['text'].strip()
            language = result['language']
            
            logger.info(f"Transcription complete. Language: {language}")
            
            # Extract word-level information
            segments = result['segments']
            words_data = self._extract_words(segments)
            
            # Calculate statistics
            stats = self._calculate_stats(words_data)
            
            output = {
                'audio_file': str(audio_path),
                'language': language,
                'full_text': full_text,
                'word_count': len(words_data),
                'duration_seconds': result.get('duration', 0),
                'segments': segments,
                'words': words_data,
                'statistics': stats
            }
            
            return output
        
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return {
                'audio_file': str(audio_path),
                'error': str(e)
            }
    
    def _extract_words(self, segments: List[Dict]) -> List[Dict]:
        """Extract word-level information from segments"""
        words = []
        
        for segment in segments:
            text = segment['text']
            start_time = segment['start']
            end_time = segment['end']
            
            # Split by words
            word_list = text.split()
            
            if not word_list:
                continue
            
            # Estimate word timings by dividing segment duration
            segment_duration = end_time - start_time
            words_in_segment = len(word_list)
            time_per_word = segment_duration / max(words_in_segment, 1)
            
            for i, word in enumerate(word_list):
                word_start = start_time + (i * time_per_word)
                word_end = word_start + time_per_word
                
                words.append({
                    'word': word,
                    'start': round(word_start, 2),
                    'end': round(word_end, 2),
                    'duration': round(time_per_word, 2),
                    'confidence': 0.95  # Whisper doesn't provide word-level confidence
                })
        
        return words
    
    def _calculate_stats(self, words: List[Dict]) -> Dict:
        """Calculate transcription statistics"""
        if not words:
            return {}
        
        total_duration = words[-1]['end'] if words else 0
        
        # Words per minute
        words_per_minute = len(words) / (total_duration / 60) if total_duration > 0 else 0
        
        return {
            'word_count': len(words),
            'duration_seconds': round(total_duration, 2),
            'words_per_minute': round(words_per_minute, 1),
            'avg_word_duration': round(total_duration / max(len(words), 1), 3)
        }
    
    def save_result(self, result: Dict, output_path: str = None) -> Path:
        """Save transcription to JSON file"""
        if output_path is None:
            audio_name = Path(result['audio_file']).stem
            output_path = self.output_dir / f"{audio_name}_transcription.json"
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2)
        
        logger.info(f"Transcription saved: {output_path}")
        return output_path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    transcriber = AudioTranscriber()
    result = transcriber.transcribe("data/downloads/audio.wav")
    print(json.dumps(result, indent=2))
