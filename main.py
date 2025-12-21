"""
COMPLETE ORCHESTRATOR - All 9 Phases Integrated
YouTube Video Analysis Pipeline - Production Ready
"""

import logging
import json
import sys
from pathlib import Path
from typing import Dict
try:
    import yaml
except Exception as e:
    raise ImportError("Missing module 'yaml' (PyYAML). Install it with 'pip install pyyaml' or 'pip install -r requirements.txt'") from e
from datetime import datetime
import time

# Import all phases
from phase1_download import VideoDownloader
from phase2_audio import AudioExtractor
from phase3_frames import FrameExtractor
from phase4a_ocr import OCRExtractor
from phase4b_charts import ChartDetector
from phase4c_objects import ObjectDetector
from phase4d_features import VisualAnalyzer
from phase5_transcription import AudioTranscriber
from phases_6_9_integration import (
    DataSynchronizer, DatasetCompiler, 
    DataValidator, OutputGenerator
)

# Setup logging
def setup_logging(log_dir: str = "logs"):
    """Configure logging for all modules with UTF-8 safe console streams and file handler."""
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    # Ensure console streams use UTF-8 and don't raise on unencodable characters
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    file_handler = logging.FileHandler(str(log_dir / 'processing.log'), encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(logging.INFO)

    # Clear any existing handlers (useful in interactive / test runs)
    if root.handlers:
        for h in list(root.handlers):
            root.removeHandler(h)

    root.addHandler(file_handler)
    root.addHandler(stream_handler)

    return logging.getLogger(__name__)


# Internal flag to avoid spamming the same log repeatedly
_dataloader_pin_memory_message_logged = False

def set_dataloader_pin_memory_policy(logger: logging.Logger | None = None):
    """Ensure DataLoader pin_memory is set according to accelerator availability.

    - If callers don't provide `pin_memory`, set it to `torch.accelerator.is_available()`.
    - If callers explicitly set `pin_memory=True` but no accelerator is available, log once and disable it.
    This is implemented by wrapping `torch.utils.data.DataLoader.__init__`.
    """
    try:
        import torch
        import warnings
    except Exception:
        return  # torch not available; nothing to do

    root_logger = logger or logging.getLogger(__name__)

    DataLoader = getattr(torch.utils.data, 'DataLoader', None)
    if DataLoader is None:
        return

    orig_init = DataLoader.__init__

    def _patched_init(self, *args, **kwargs):
        global _dataloader_pin_memory_message_logged
        pin = kwargs.get('pin_memory', None)
        has_accel = bool(getattr(torch, 'accelerator', None) and torch.accelerator.is_available())
        if pin is None:
            kwargs['pin_memory'] = has_accel
        else:
            # If user requested pinning but we have no accelerator, disable and log (only once)
            if pin and not has_accel:
                if not _dataloader_pin_memory_message_logged:
                    try:
                        root_logger.info('GPU not found, disabling pin_memory for DataLoader')
                    except Exception:
                        pass
                    _dataloader_pin_memory_message_logged = True
                kwargs['pin_memory'] = False
        return orig_init(self, *args, **kwargs)

    # Apply the patch (idempotent)
    if getattr(DataLoader.__init__, '__wrapped_by_policy__', False) is not True:
        _patched_init.__wrapped_by_policy__ = True
        DataLoader.__init__ = _patched_init


class VideoAnalysisPipeline:
    """Complete video analysis pipeline (all 9 phases)"""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize pipeline"""
        self.logger = logging.getLogger(__name__)
        self.config = self._load_config(config_path)
        self._create_directories()
        self.logger.info("Pipeline initialized - All 9 phases ready")
    
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            self.logger.error(f"Config not found: {config_path}")
            raise
    
    def _create_directories(self):
        """Create all directories"""
        dirs = self.config.get('directories', {})
        for dir_name, dir_path in dirs.items():
            Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    def process_video(self, youtube_url: str) -> Dict:
        """Process video through all 9 phases"""
        try:
            self.logger.info("="*80)
            self.logger.info("STARTING COMPLETE VIDEO ANALYSIS PIPELINE")
            self.logger.info("="*80)
            
            start_time = datetime.now()
            
            results = {
                'url': youtube_url,
                'start_time': start_time.isoformat(),
                'phases': {}
            }
            
            # PHASE 1: Download
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 1: Download Video")
            self.logger.info("="*80)
            downloader = VideoDownloader(
                output_dir=self.config['directories']['downloads']
            )
            phase1 = downloader.download(youtube_url)
            results['phases']['phase1_download'] = phase1
            
            if not phase1['success']:
                self.logger.error("Download failed - stopping pipeline")
                return results
            
            video_path = phase1['file_path']
            self.logger.info(f"✓ Video ready: {video_path}")
            
            # PHASE 2: Extract Audio
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 2: Extract Audio")
            self.logger.info("="*80)
            audio_extractor = AudioExtractor(
                output_dir=self.config['directories']['downloads']
            )
            phase2 = audio_extractor.extract(video_path)
            results['phases']['phase2_audio'] = phase2
            
            if not phase2['success']:
                self.logger.error("Audio extraction failed - stopping pipeline")
                return results
            
            audio_path = phase2['file_path']
            self.logger.info(f"✓ Audio ready: {audio_path}")
            
            # PHASE 3: Extract Frames
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 3: Extract Frames")
            self.logger.info("="*80)
            frame_extractor = FrameExtractor(
                output_dir=self.config['directories']['frames'],
                target_fps=self.config['video']['target_fps']
            )
            phase3 = frame_extractor.extract(video_path)
            results['phases']['phase3_frames'] = phase3
            
            if not phase3['success']:
                self.logger.error("Frame extraction failed")
                return results
            
            frames_count = phase3['frames_extracted']
            frames_metadata = phase3['metadata']['frames_metadata']
            self.logger.info(f"✓ Frames extracted: {frames_count}")
            
            # Get frame paths
            frame_dir = Path(self.config['directories']['frames'])
            frame_paths = sorted(frame_dir.glob('frame_*.jpg'))
            
            # PHASE 4A: OCR Text Extraction
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 4A: OCR Text Extraction")
            self.logger.info("="*80)
            ocr_extractor = OCRExtractor(
                output_dir=self.config['directories']['analysis']
            )
            batch_size = self.config['processing']['batch_size']
            ocr_all_results = []
            
            for i in range(0, len(frame_paths), batch_size):
                batch = frame_paths[i:i+batch_size]
                batch_str = [str(p) for p in batch]
                self.logger.info(f"Processing OCR batch {i//batch_size + 1} ({len(batch)} frames)")
                # Use configured number of workers for OCR batches
                num_workers = self.config.get('processing', {}).get('num_workers', 1)
                batch_results = ocr_extractor.extract_batch(batch_str, num_workers=num_workers)
                ocr_all_results.extend(batch_results)
            
            self.logger.info(f"✓ OCR complete: {len(ocr_all_results)} frames analyzed")
            
            # PHASE 4B: Chart Detection
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 4B: Chart Detection")
            self.logger.info("="*80)
            chart_detector = ChartDetector(
                output_dir=self.config['directories']['analysis']
            )
            charts_all_results = []
            
            for i in range(0, len(frame_paths), batch_size):
                batch = frame_paths[i:i+batch_size]
                batch_str = [str(p) for p in batch]
                self.logger.info(f"Processing chart detection batch {i//batch_size + 1}")
                batch_results = chart_detector.detect_batch(batch_str)
                charts_all_results.extend(batch_results)
            
            self.logger.info(f"✓ Chart detection complete: {len(charts_all_results)} frames analyzed")
            
            # PHASE 4C: Object Detection
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 4C: Object Detection")
            self.logger.info("="*80)
            object_detector = ObjectDetector(
                output_dir=self.config['directories']['analysis']
            )
            objects_all_results = []
            
            for i in range(0, len(frame_paths), batch_size):
                batch = frame_paths[i:i+batch_size]
                batch_str = [str(p) for p in batch]
                self.logger.info(f"Processing object detection batch {i//batch_size + 1}")
                batch_results = object_detector.detect_batch(batch_str)
                objects_all_results.extend(batch_results)
            
            self.logger.info(f"✓ Object detection complete: {len(objects_all_results)} frames analyzed")
            
            # PHASE 4D: Visual Features
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 4D: Visual Features Analysis")
            self.logger.info("="*80)
            visual_analyzer = VisualAnalyzer(
                output_dir=self.config['directories']['analysis']
            )
            features_all_results = visual_analyzer.analyze_batch(
                [str(p) for p in frame_paths]
            )
            self.logger.info(f"✓ Visual analysis complete: {len(features_all_results)} frames analyzed")
            
            # PHASE 5: Audio Transcription
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 5: Audio Transcription")
            self.logger.info("="*80)
            transcriber = AudioTranscriber(
                output_dir=self.config['directories']['transcription'],
                model_size=self.config['audio']['model_size']
            )
            phase5 = transcriber.transcribe(audio_path)
            transcriber.save_result(phase5)
            self.logger.info(f"✓ Transcription complete: {phase5.get('word_count', 0)} words")
            
            # PHASE 6: Synchronization
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 6: Synchronize Data")
            self.logger.info("="*80)
            synchronizer = DataSynchronizer(
                output_dir=self.config['directories']['output']
            )
            
            # Add frame_id to results
            for i, result in enumerate(ocr_all_results):
                result['frame_id'] = i
            for i, result in enumerate(charts_all_results):
                result['frame_id'] = i
            for i, result in enumerate(objects_all_results):
                result['frame_id'] = i
            for i, result in enumerate(features_all_results):
                result['frame_id'] = i
            
            synchronized_records = synchronizer.synchronize(
                frames_metadata, ocr_all_results, charts_all_results,
                objects_all_results, features_all_results, phase5
            )
            self.logger.info(f"✓ Synchronization complete: {len(synchronized_records)} unified records")
            
            # PHASE 7: Dataset Compilation
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 7: Compile Datasets")
            self.logger.info("="*80)
            compiler = DatasetCompiler(
                output_dir=self.config['directories']['output']
            )
            compile_result = compiler.compile(synchronized_records, phase1['metadata'])
            results['phases']['phase7_dataset'] = compile_result
            self.logger.info(f"✓ Dataset compiled to 4 formats")
            
            # PHASE 8: Validation
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 8: Validate Quality")
            self.logger.info("="*80)
            validator = DataValidator()
            validation_result = validator.validate(synchronized_records)
            results['phases']['phase8_validation'] = validation_result
            self.logger.info(f"✓ Validation complete - {'VALID' if validation_result['valid'] else 'ISSUES FOUND'}")
            
            # PHASE 9: Output Generation
            self.logger.info("\n" + "="*80)
            self.logger.info("PHASE 9: Generate Output Report")
            self.logger.info("="*80)
            output_gen = OutputGenerator(
                output_dir=self.config['directories']['output']
            )
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds() / 60
            report_path = output_gen.generate(validation_result, duration)
            self.logger.info(f"✓ Report generated: {report_path}")
            
            # Final summary
            results['end_time'] = end_time.isoformat()
            results['duration_minutes'] = duration
            results['status'] = 'success'
            
            self.logger.info("\n" + "="*80)
            self.logger.info("✓ PIPELINE COMPLETE - ALL 9 PHASES SUCCESSFUL")
            self.logger.info("="*80)
            self.logger.info(f"Processing time: {duration:.1f} minutes")
            self.logger.info(f"Output directory: {self.config['directories']['output']}")
            self.logger.info("="*80 + "\n")
            
            return results
        
        except Exception as e:
            self.logger.error(f"Pipeline failed: {e}", exc_info=True)
            return {
                'url': youtube_url,
                'status': 'failed',
                'error': str(e)
            }
    
    def save_results(self, results: Dict, output_path: str = None):
        """Save results"""
        if output_path is None:
            output_path = (
                Path(self.config['directories']['output']) /
                f"pipeline_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            )
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        self.logger.info(f"Results saved: {output_path}")
        return output_path


def main():
    """Main entry point"""
    logger = setup_logging()
    # Enforce sensible pin_memory policy for DataLoaders used in dependencies
    set_dataloader_pin_memory_policy(logger)

    logger.info("Starting YouTube Video Analysis Pipeline")
    
    try:
        pipeline = VideoAnalysisPipeline(config_path="config.yaml")
    except Exception as e:
        logger.error(f"Pipeline initialization failed: {e}")
        return 1
    
    # Get YouTube URL
    if len(sys.argv) > 1:
        youtube_url = sys.argv[1]
    else:
        youtube_url = input("Enter YouTube URL: ").strip()
    
    if not youtube_url:
        logger.error("No URL provided")
        return 1
    
    # Process video
    results = pipeline.process_video(youtube_url)
    
    # Save results
    pipeline.save_results(results)
    
    # Print summary
    logger.info("\nFINAL RESULTS:")
    logger.info(json.dumps(results, indent=2, default=str))
    
    return 0 if results.get('status') == 'success' else 1


if __name__ == "__main__":
    sys.exit(main())
