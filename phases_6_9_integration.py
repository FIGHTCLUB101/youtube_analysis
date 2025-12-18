"""
Phases 6-9: Data Integration, Compilation, Validation & Output
Synchronize all data, compile datasets, validate quality, generate output
"""

import logging
import json
import csv
import sqlite3
from pathlib import Path
from typing import Dict, List
from datetime import datetime

logger = logging.getLogger(__name__)


class DataSynchronizer:
    """Phase 6: Synchronize frame analysis with audio transcription"""
    
    def __init__(self, output_dir: str = "data/output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def synchronize(self, 
                   frames_metadata: List[Dict],
                   ocr_data: List[Dict],
                   charts_data: List[Dict],
                   objects_data: List[Dict],
                   features_data: List[Dict],
                   audio_transcription: Dict) -> List[Dict]:
        """
        Synchronize all data sources by frame
        """
        logger.info("Synchronizing data sources...")
        
        # Index data by frame_id
        ocr_by_frame = {d.get('frame_id'): d for d in ocr_data if 'frame_id' in d}
        charts_by_frame = {d.get('frame_id'): d for d in charts_data if 'frame_id' in d}
        objects_by_frame = {d.get('frame_id'): d for d in objects_data if 'frame_id' in d}
        features_by_frame = {d.get('frame_id'): d for d in features_data if 'frame_id' in d}
        
        # Get audio words
        audio_words = audio_transcription.get('words', [])
        
        # Create unified records
        unified_records = []
        
        for frame_meta in frames_metadata:
            frame_id = frame_meta.get('frame_id')
            timestamp = frame_meta.get('timestamp_sec', 0)
            
            # Find matching audio
            audio_text, audio_conf = self._find_audio_at_timestamp(audio_words, timestamp)
            
            # Create unified record
            record = {
                'frame_id': frame_id,
                'timestamp': timestamp,
                'image_file': frame_meta.get('file_path', ''),
                
                'ocr': ocr_by_frame.get(frame_id, {}),
                'charts': charts_by_frame.get(frame_id, {}),
                'objects': objects_by_frame.get(frame_id, {}),
                'features': features_by_frame.get(frame_id, {}),
                
                'audio_sync': {
                    'text': audio_text,
                    'confidence': audio_conf
                }
            }
            
            unified_records.append(record)
        
        logger.info(f"Synchronized {len(unified_records)} records")
        return unified_records
    
    def _find_audio_at_timestamp(self, words: List[Dict], timestamp: float) -> tuple:
        """Find audio text at given timestamp"""
        matching_words = []
        confidences = []
        
        frame_start = timestamp
        frame_end = timestamp + 0.4  # 2.5 FPS = 0.4 sec per frame
        
        for word_data in words:
            word_start = word_data.get('start', 0)
            word_end = word_data.get('end', 0)
            
            # Check if word overlaps with frame time
            if word_start < frame_end and word_end > frame_start:
                matching_words.append(word_data.get('word', ''))
                confidences.append(word_data.get('confidence', 0.95))
        
        audio_text = ' '.join(matching_words)
        avg_conf = sum(confidences) / len(confidences) if confidences else 0
        
        return audio_text, avg_conf


class DatasetCompiler:
    """Phase 7: Compile dataset to multiple formats"""
    
    def __init__(self, output_dir: str = "data/output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def compile(self, records: List[Dict], metadata: Dict) -> Dict:
        """Compile to all formats"""
        logger.info("Compiling dataset...")
        
        results = {}
        
        # JSON format
        json_path = self._save_json(records, metadata)
        results['json'] = str(json_path)
        
        # JSONL format
        jsonl_path = self._save_jsonl(records)
        results['jsonl'] = str(jsonl_path)
        
        # CSV format
        csv_path = self._save_csv(records)
        results['csv'] = str(csv_path)
        
        # SQLite format
        db_path = self._save_sqlite(records, metadata)
        results['sqlite'] = str(db_path)
        
        logger.info("Dataset compilation complete")
        return results
    
    def _save_json(self, records: List[Dict], metadata: Dict) -> Path:
        """Save to JSON format"""
        output_path = self.output_dir / 'final_dataset.json'
        
        dataset = {
            'metadata': {
                **metadata,
                'compilation_date': datetime.now().isoformat(),
                'total_frames': len(records)
            },
            'frames': records
        }
        
        with open(output_path, 'w') as f:
            json.dump(dataset, f, indent=2)
        
        logger.info(f"JSON dataset saved: {output_path}")
        return output_path
    
    def _save_jsonl(self, records: List[Dict]) -> Path:
        """Save to JSONL format"""
        output_path = self.output_dir / 'final_dataset.jsonl'
        
        with open(output_path, 'w') as f:
            for record in records:
                f.write(json.dumps(record) + '\n')
        
        logger.info(f"JSONL dataset saved: {output_path}")
        return output_path
    
    def _save_csv(self, records: List[Dict]) -> Path:
        """Save to CSV format (flattened)"""
        output_path = self.output_dir / 'final_dataset.csv'
        
        # Flatten records
        flat_records = []
        for r in records:
            flat = {
                'frame_id': r.get('frame_id'),
                'timestamp': r.get('timestamp'),
                'image_file': r.get('image_file'),
                'ocr_text': r.get('ocr', {}).get('full_text', ''),
                'ocr_confidence': r.get('ocr', {}).get('confidence', 0),
                'charts_detected': r.get('charts', {}).get('detected', False),
                'charts_count': r.get('charts', {}).get('chart_count', 0),
                'objects_count': r.get('objects', {}).get('object_count', 0),
                'brightness': r.get('features', {}).get('brightness', {}).get('mean', 0),
                'contrast': r.get('features', {}).get('contrast', {}).get('score', 0),
                'audio_text': r.get('audio_sync', {}).get('text', ''),
                'audio_confidence': r.get('audio_sync', {}).get('confidence', 0)
            }
            flat_records.append(flat)
        
        if flat_records:
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=flat_records[0].keys())
                writer.writeheader()
                writer.writerows(flat_records)
        
        logger.info(f"CSV dataset saved: {output_path}")
        return output_path
    
    def _save_sqlite(self, records: List[Dict], metadata: Dict) -> Path:
        """Save to SQLite database"""
        output_path = self.output_dir / 'final_dataset.db'
        
        conn = sqlite3.connect(output_path)
        cursor = conn.cursor()
        
        # Create schema
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS frames (
                frame_id INTEGER PRIMARY KEY,
                timestamp REAL,
                image_file TEXT,
                ocr_text TEXT,
                ocr_confidence REAL,
                charts_detected BOOLEAN,
                charts_count INTEGER,
                objects_count INTEGER,
                brightness REAL,
                contrast REAL,
                audio_text TEXT,
                audio_confidence REAL
            )
        ''')
        
        # Insert data
        for r in records:
            cursor.execute('''
                INSERT INTO frames VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                r.get('frame_id'),
                r.get('timestamp'),
                r.get('image_file'),
                r.get('ocr', {}).get('full_text', ''),
                r.get('ocr', {}).get('confidence', 0),
                r.get('charts', {}).get('detected', False),
                r.get('charts', {}).get('chart_count', 0),
                r.get('objects', {}).get('object_count', 0),
                r.get('features', {}).get('brightness', {}).get('mean', 0),
                r.get('features', {}).get('contrast', {}).get('score', 0),
                r.get('audio_sync', {}).get('text', ''),
                r.get('audio_sync', {}).get('confidence', 0)
            ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"SQLite database saved: {output_path}")
        return output_path


class DataValidator:
    """Phase 8: Validate data quality"""
    
    def validate(self, records: List[Dict]) -> Dict:
        """Validate dataset"""
        logger.info("Validating dataset...")
        
        issues = []
        warnings = []
        
        # Check completeness
        ocr_found = sum(1 for r in records if r.get('ocr', {}).get('text_detected'))
        charts_found = sum(1 for r in records if r.get('charts', {}).get('detected'))
        objects_found = sum(1 for r in records if r.get('objects', {}).get('object_count', 0) > 0)
        audio_sync = sum(1 for r in records if r.get('audio_sync', {}).get('text'))
        
        # Calculate statistics
        stats = {
            'total_frames': len(records),
            'frames_with_ocr': ocr_found,
            'frames_with_charts': charts_found,
            'frames_with_objects': objects_found,
            'frames_with_audio_sync': audio_sync,
            'ocr_percent': (ocr_found / len(records) * 100) if records else 0,
            'charts_percent': (charts_found / len(records) * 100) if records else 0
        }
        
        # Validate ranges
        for r in records:
            if r.get('timestamp', 0) < 0:
                issues.append(f"Frame {r['frame_id']}: Invalid timestamp")
        
        logger.info(json.dumps(stats, indent=2))
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'statistics': stats
        }


class OutputGenerator:
    """Phase 9: Generate final report and output"""
    
    def __init__(self, output_dir: str = "data/output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(self, validation_result: Dict, processing_time: float) -> Path:
        """Generate summary report"""
        logger.info("Generating output report...")
        
        report_path = self.output_dir / 'processing_report.txt'
        
        with open(report_path, 'w') as f:
            f.write("="*70 + "\n")
            f.write("VIDEO ANALYSIS DATASET - PROCESSING REPORT\n")
            f.write("="*70 + "\n\n")
            
            f.write("PROCESSING SUMMARY\n")
            f.write("-"*70 + "\n")
            f.write(f"Completion Date: {datetime.now().isoformat()}\n")
            f.write(f"Processing Time: {processing_time:.1f} minutes\n")
            f.write(f"Status: {'SUCCESS' if validation_result['valid'] else 'COMPLETED WITH ISSUES'}\n\n")
            
            stats = validation_result.get('statistics', {})
            f.write("DATA STATISTICS\n")
            f.write("-"*70 + "\n")
            f.write(f"Total Frames Processed: {stats.get('total_frames', 0)}\n")
            f.write(f"Frames with Text (OCR): {stats.get('frames_with_ocr', 0)} ({stats.get('ocr_percent', 0):.1f}%)\n")
            f.write(f"Frames with Charts: {stats.get('frames_with_charts', 0)} ({stats.get('charts_percent', 0):.1f}%)\n")
            f.write(f"Frames with Objects: {stats.get('frames_with_objects', 0)}\n")
            f.write(f"Frames with Audio Sync: {stats.get('frames_with_audio_sync', 0)}\n\n")
            
            if validation_result['issues']:
                f.write("ISSUES FOUND\n")
                f.write("-"*70 + "\n")
                for issue in validation_result['issues']:
                    f.write(f"• {issue}\n")
                f.write("\n")
            
            if validation_result['warnings']:
                f.write("WARNINGS\n")
                f.write("-"*70 + "\n")
                for warning in validation_result['warnings']:
                    f.write(f"• {warning}\n")
                f.write("\n")
            
            f.write("OUTPUT FILES GENERATED\n")
            f.write("-"*70 + "\n")
            f.write("✓ final_dataset.json (Complete structure)\n")
            f.write("✓ final_dataset.jsonl (Line-delimited)\n")
            f.write("✓ final_dataset.csv (Spreadsheet format)\n")
            f.write("✓ final_dataset.db (SQLite database)\n\n")
            
            f.write("="*70 + "\n")
            f.write("Processing complete. Datasets ready for analysis!\n")
            f.write("="*70 + "\n")
        
        logger.info(f"Report generated: {report_path}")
        return report_path
