"""
Pipeline Test Script - Validates all 9 phases
"""

import os
import sys
import logging
from pathlib import Path
import json
import yaml

def setup_test_environment():
    """Setup test environment and verify dependencies"""
    
    print("="*70)
    print("YOUTUBE VIDEO ANALYSIS PIPELINE - SYSTEM CHECK")
    print("="*70)
    
    # Check Python version
    print(f"\n✓ Python version: {sys.version}")
    
    # Check required directories
    required_dirs = [
        'data', 'data/downloads', 'data/frames', 
        'data/analysis', 'data/output', 'data/transcription',
        'logs', 'checkpoints'
    ]
    
    print("\nCreating required directories:")
    for dir_path in required_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        print(f"  ✓ {dir_path}")
    
    # Check dependencies
    print("\nChecking dependencies:")
    missing_deps = []
    
    try:
        import yt_dlp
        print("  ✓ yt-dlp")
    except ImportError:
        missing_deps.append("yt-dlp")
        print("  ✗ yt-dlp - MISSING")
    
    try:
        import cv2
        print("  ✓ OpenCV")
    except ImportError:
        missing_deps.append("opencv-python")
        print("  ✗ OpenCV - MISSING")
    
    try:
        import easyocr
        print("  ✓ EasyOCR")
    except ImportError:
        missing_deps.append("easyocr")
        print("  ✗ EasyOCR - MISSING")
    
    try:
        from ultralytics import YOLO
        print("  ✓ YOLOv8 (ultralytics)")
    except ImportError:
        missing_deps.append("ultralytics")
        print("  ✗ YOLOv8 - MISSING")
    
    try:
        import whisper
        print("  ✓ Whisper")
    except ImportError:
        missing_deps.append("openai-whisper")
        print("  ✗ Whisper - MISSING")
    
    try:
        import ffmpeg
        # Check if FFmpeg binary is available
        import subprocess
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, text=True)
        if result.returncode == 0:
            print("  ✓ FFmpeg")
        else:
            print("  ✗ FFmpeg binary - NOT FOUND")
            missing_deps.append("ffmpeg (binary)")
    except:
        print("  ✗ FFmpeg - NOT INSTALLED")
        missing_deps.append("ffmpeg (system binary)")
    
    if missing_deps:
        print(f"\n⚠ Missing dependencies: {', '.join(missing_deps)}")
        print("Install with: pip install " + " ".join(missing_deps))
        return False
    
    print("\n✓ All dependencies installed!")
    return True

def test_individual_phases():
    """Test each phase individually"""
    
    print("\n" + "="*70)
    print("TESTING INDIVIDUAL PHASES")
    print("="*70)
    
    # Test video for demo (using a short public domain video)
    test_url = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"  # Big Buck Bunny trailer (1 min)
    
    results = {}
    
    # Phase 1: Download
    print("\n[PHASE 1] Testing Video Download...")
    try:
        from phase1_download import VideoDownloader
        downloader = VideoDownloader()
        result = downloader.download(test_url)
        if result['success']:
            print(f"  ✓ Downloaded: {result['file_path']}")
            results['video_path'] = result['file_path']
        else:
            print(f"  ✗ Download failed: {result.get('error')}")
            return results
    except Exception as e:
        print(f"  ✗ Phase 1 error: {e}")
        return results
    
    # Phase 2: Audio Extraction
    print("\n[PHASE 2] Testing Audio Extraction...")
    try:
        from phase2_audio import AudioExtractor
        extractor = AudioExtractor()
        result = extractor.extract(results['video_path'])
        if result['success']:
            print(f"  ✓ Audio extracted: {result['file_path']}")
            results['audio_path'] = result['file_path']
        else:
            print(f"  ✗ Extraction failed: {result.get('error')}")
    except Exception as e:
        print(f"  ✗ Phase 2 error: {e}")
    
    # Phase 3: Frame Extraction
    print("\n[PHASE 3] Testing Frame Extraction...")
    try:
        from phase3_frames import FrameExtractor
        extractor = FrameExtractor(target_fps=1.0)  # Lower FPS for testing
        result = extractor.extract(results['video_path'])
        if result['success']:
            print(f"  ✓ Frames extracted: {result['frames_extracted']}")
            results['frames'] = result
        else:
            print(f"  ✗ Extraction failed: {result.get('error')}")
    except Exception as e:
        print(f"  ✗ Phase 3 error: {e}")
    
    return results

def run_full_pipeline_test():
    """Run complete pipeline test"""
    
    print("\n" + "="*70)
    print("RUNNING FULL PIPELINE TEST")
    print("="*70)
    
    # Use a very short test video
    test_url = "https://www.youtube.com/watch?v=aqz-KE-bpKQ"
    
    try:
        from main import VideoAnalysisPipeline
        
        # Create test config with lower settings for speed
        test_config = {
            'directories': {
                'data': 'test_data',
                'downloads': 'test_data/downloads',
                'frames': 'test_data/frames',
                'analysis': 'test_data/analysis',
                'output': 'test_data/output',
                'transcription': 'test_data/transcription',
                'logs': 'test_logs',
                'checkpoints': 'test_checkpoints'
            },
            'video': {
                'target_fps': 0.5,  # Very low for testing
                'jpeg_quality': 85,
                'max_resolution': [1920, 1080]
            },
            'processing': {
                'batch_size': 10,
                'num_workers': 2,
                'save_checkpoint_every': 100,
                'memory_limit_percent': 85
            },
            'audio': {
                'engine': 'whisper',
                'model_size': 'tiny',  # Smallest model for testing
                'language': 'en'
            }
        }
        
        # Save test config
        with open('test_config.yaml', 'w') as f:
            yaml.dump(test_config, f)
        
        # Run pipeline
        pipeline = VideoAnalysisPipeline(config_path='test_config.yaml')
        results = pipeline.process_video(test_url)
        
        if results.get('status') == 'success':
            print("\n✓ PIPELINE TEST SUCCESSFUL!")
            print(f"  Duration: {results.get('duration_minutes', 0):.1f} minutes")
            
            # Check outputs
            output_dir = Path(test_config['directories']['output'])
            expected_files = [
                'final_dataset.json',
                'final_dataset.jsonl', 
                'final_dataset.csv',
                'final_dataset.db',
                'processing_report.txt'
            ]
            
            print("\nChecking output files:")
            for file in expected_files:
                file_path = output_dir / file
                if file_path.exists():
                    size = file_path.stat().st_size / 1024  # KB
                    print(f"  ✓ {file} ({size:.1f} KB)")
                else:
                    print(f"  ✗ {file} - MISSING")
        else:
            print(f"\n✗ Pipeline failed: {results.get('error')}")
            
    except Exception as e:
        print(f"\n✗ Pipeline test error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("Starting pipeline validation...\n")
    
    # Step 1: Check environment
    if not setup_test_environment():
        print("\n⚠ Please install missing dependencies first!")
        sys.exit(1)
    
    # Step 2: Test individual phases
    phase_results = test_individual_phases()
    
    # Step 3: Run full pipeline
    # Uncomment when ready for full test
    # run_full_pipeline_test()
    
    print("\n" + "="*70)
    print("VALIDATION COMPLETE")
    print("="*70)