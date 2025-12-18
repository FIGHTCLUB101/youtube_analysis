import json
from pathlib import Path
import subprocess
import types

import pytest

from phase2_audio import AudioExtractor


def test_sanitize_filename_basic(tmp_path):
    ae = AudioExtractor(output_dir=str(tmp_path))
    # Contains forbidden characters and control whitespace
    raw = '  bad<>name:*.mp4\n'
    sanitized = ae._sanitize_filename(raw)

    # Ensure forbidden characters removed/replaced, no control chars, not empty
    assert '<' not in sanitized and '>' not in sanitized
    assert ':' not in sanitized and '*' not in sanitized
    assert '\n' not in sanitized and '\r' not in sanitized
    assert sanitized != ''


def test_sanitize_filename_empty():
    ae = AudioExtractor()
    assert ae._sanitize_filename('') == 'file'


def test_audio_path_construction_and_extract(tmp_path, monkeypatch):
    ae = AudioExtractor(output_dir=str(tmp_path))

    # Create a real video file with a safe name, then fake the Path.stem to include forbidden characters
    real_video = tmp_path / 'safe_name.mp4'
    real_video.write_text('x')

    # Fake Path class that returns a problematic stem while delegating other ops to the real Path
    import phase2_audio as p2mod
    class FakePath:
        def __init__(self, path):
            from pathlib import Path as _RealPath
            self._p = _RealPath(path)
        def exists(self):
            return self._p.exists()
        def __str__(self):
            return str(self._p)
        def __fspath__(self):
            return str(self._p)
        @property
        def stem(self):
            return 'weird<>name?'
        def stat(self):
            return self._p.stat()

    # Monkeypatch the Path used inside phase2_audio so video_path.stem returns the problematic string
    monkeypatch.setattr(p2mod, 'Path', FakePath)

    # Expected audio filename (sanitizer should clean the fake stem)
    safe_stem = ae._sanitize_filename('weird<>name?')
    expected_audio = tmp_path / f"{safe_stem}_audio.wav"

    # Fake subprocess.run to simulate ffmpeg and ffprobe
    def fake_run(cmd, capture_output=False, text=False, check=False):
        class Result:
            def __init__(self, returncode=0, stdout='', stderr=''):
                self.returncode = returncode
                self.stdout = stdout
                self.stderr = stderr

        if cmd[0] == 'ffmpeg':
            # Simulate ffmpeg creating the audio file
            expected_audio.write_bytes(b"FAKEAUDIO")
            return Result(returncode=0, stderr='')
        elif cmd[0] == 'ffprobe':
            # Return a minimal JSON structure expected by _get_audio_stats
            fake_stdout = json.dumps({
                'format': {'size': str(expected_audio.stat().st_size), 'duration': '1.0', 'bit_rate': '128000'},
                'streams': [{'sample_rate': '16000', 'channels': 1}]
            })
            return Result(returncode=0, stdout=fake_stdout)
        else:
            return Result(returncode=0)

    monkeypatch.setattr(subprocess, 'run', fake_run)

    result = ae.extract(str(real_video))

    assert result['success'] is True
    assert Path(result['file_path']).exists()
    assert result['file_path'] == str(expected_audio)
    assert 'stats' in result and result['stats']['file_size_bytes'] > 0
