# 🔧 SETUP GUIDE - Complete Installation Instructions

**For Intel i5-1135G7 CPU (No GPU)**

---

## STEP 1: Prerequisites Check ✅

Before starting, ensure you have:

- [ ] Python 3.8+ installed
- [ ] pip (Python package manager) working
- [ ] ~5 GB free disk space
- [ ] Internet connection (for model downloads)
- [ ] 30 minutes for full setup

### Check Python Installation

```bash
python --version
# Should show Python 3.8 or higher

pip --version
# Should show pip version
```

If not installed, download from https://www.python.org/

---

## STEP 2: Clone/Download Project

```bash
# Navigate to your desired location
cd ~/projects/  # or wherever you want

# Clone (if using git)
git clone https://github.com/yourusername/youtube-video-analysis.git
cd youtube-video-analysis

# Or download ZIP and extract
unzip youtube-video-analysis.zip
cd youtube-video-analysis
```

---

## STEP 3: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate

# You should see (venv) in your terminal
```

---

## STEP 4: Install Python Dependencies

```bash
# Upgrade pip first
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt

# This takes 5-10 minutes (don't interrupt!)
# You'll see: Successfully installed yt-dlp, ffmpeg-python, opencv-python, ...

# Verify installation
python -c "import yt_dlp; print('✓ yt-dlp installed')"
python -c "import cv2; print('✓ OpenCV installed')"
python -c "import whisper; print('✓ Whisper installed')"
```

---

## STEP 5: Install FFmpeg (System Level)

FFmpeg must be installed **outside** of Python:

### On Ubuntu/Debian:
```bash
sudo apt-get update
sudo apt-get install ffmpeg

# Verify
ffmpeg -version
```

### On macOS:
```bash
# Using Homebrew (recommended)
brew install ffmpeg

# Or using MacPorts
sudo port install ffmpeg

# Verify
ffmpeg -version
```

### On Windows:
1. Download from: https://ffmpeg.org/download.html
2. Choose "Windows builds" → "get packages & executable files"
3. Download full build (includes ffmpeg, ffprobe)
4. Extract to a folder (e.g., `C:\ffmpeg\`)
5. Add to PATH:
   - Right-click "This PC" → Properties
   - Advanced system settings → Environment Variables
   - Edit PATH → Add `C:\ffmpeg\bin`
   - Restart terminal

```bash
# Verify
ffmpeg -version
```

---

## STEP 6: Create Project Directories

```bash
# Create all necessary directories
mkdir -p data/downloads
mkdir -p data/frames
mkdir -p data/analysis
mkdir -p data/transcription
mkdir -p data/output
mkdir -p logs
mkdir -p checkpoints

# Verify
ls -la data/
```

---

## STEP 7: Configure Settings (Optional)

Edit `config.yaml` if you want to customize:

```bash
# Open config file
nano config.yaml  # Or use your editor

# For Intel i5-1135G7 (CPU), default settings are already optimized!
# Only change if you have specific needs:
# - Increase batch_size if you have >12GB RAM
# - Decrease batch_size if you have issues
# - Change target_fps if you want fewer/more frames
```

---

## STEP 8: Test Installation

```bash
# Test all modules load correctly
python -c "
from phase1_download import VideoDownloader
from phase2_audio import AudioExtractor
from phase3_frames import FrameExtractor
from phase4a_ocr import OCRExtractor
print('✓ All modules loaded successfully!')
"

# Test with a simple video
python main.py

# Or with URL:
python main.py "https://youtube.com/watch?v=jNQXAC9IVRw"
```

---

## STEP 9: Verify Output

Check if processing works:

```bash
# Look for downloaded video
ls -la data/downloads/

# Look for extracted frames
ls -la data/frames/ | head -20

# Look for analysis results
ls -la data/analysis/

# Look for final dataset
ls -la data/output/
```

Expected files:
- `data/output/final_dataset.json` ✓
- `data/output/final_dataset.jsonl` ✓
- `data/output/final_dataset.csv` ✓
- `data/output/final_dataset.db` ✓

---

## STEP 10: Handle Common Setup Issues

### Issue: "python: command not found"
```bash
# Use python3 instead
python3 --version
python3 -m venv venv
# Then replace 'python' with 'python3' in commands
```

### Issue: "pip: command not found"
```bash
# Try pip3
pip3 --version
pip3 install -r requirements.txt
```

### Issue: "ffmpeg: command not found"
```bash
# Verify installation
which ffmpeg  # On Mac/Linux
where ffmpeg  # On Windows

# If not found, reinstall:
# macOS: brew install ffmpeg
# Ubuntu: sudo apt-get install ffmpeg
# Windows: Download and add to PATH
```

### Issue: "No module named 'yt_dlp'"
```bash
# Reinstall specific package
pip install yt-dlp

# Or reinstall all
pip install -r requirements.txt
```

### Issue: Module build errors
```bash
# May need build tools
# Ubuntu/Debian:
sudo apt-get install python3-dev build-essential

# Then reinstall
pip install -r requirements.txt
```

### Issue: Memory/RAM issues
```yaml
# In config.yaml, reduce batch size:
processing:
  batch_size: 25  # Reduced from 50
  memory_limit_percent: 75  # Lowered from 85
```

### Issue: Slow processing
```bash
# Check CPU usage
# On macOS/Linux:
top

# If not maxed out, could increase batch_size:
# In config.yaml:
processing:
  batch_size: 100  # Increase from 50
```

---

## COMPLETE CHECKLIST

Before using system:

✅ Python 3.8+ installed and working
✅ Virtual environment created and activated
✅ Python packages installed (pip install -r requirements.txt)
✅ FFmpeg installed system-wide (ffmpeg -version works)
✅ Project directories created
✅ config.yaml reviewed and customized (if needed)
✅ All modules load without errors (python -c "import...")
✅ Test run completed successfully
✅ Output files generated

---

## NEXT STEPS

1. ✅ **Activate virtual environment**
   ```bash
   source venv/bin/activate  # or venv\Scripts\activate on Windows
   ```

2. ✅ **Run on your first video**
   ```bash
   python main.py "https://youtube.com/watch?v=your_url_here"
   ```

3. ✅ **Monitor progress**
   ```bash
   tail -f logs/processing.log
   ```

4. ✅ **Check results**
   ```bash
   ls -la data/output/
   ```

---

## PERFORMANCE EXPECTATIONS

**On Intel i5-1135G7:**
- 30-minute video = ~2 hours processing
- 4,500 frames extracted
- 350-570 MB output data
- 90-95% accuracy

---

## HELPFUL COMMANDS

```bash
# Activate environment
source venv/bin/activate

# Deactivate environment
deactivate

# Update packages
pip install --upgrade -r requirements.txt

# Check installed versions
pip freeze

# View help
python main.py --help

# Run with verbose logging
python main.py "url" --verbose

# Process multiple videos
for url in $(cat urls.txt); do python main.py "$url"; done

# Check disk usage
du -sh data/

# Clean up (remove downloads, keep outputs)
rm -rf data/downloads/* data/frames/* data/analysis/*
```

---

## 🎯 YOU'RE READY!

Once setup is complete, you can:

1. **Process any YouTube video** → Full dataset in 2 hours
2. **Automate analysis** → Process 10+ videos overnight
3. **Integrate results** → Use datasets in ML, analytics, etc.
4. **Customize settings** → Adjust for your needs
5. **Scale up** → Process 100+ videos with parallelization

---

## 📞 TROUBLESHOOTING

**Still having issues?**

1. Check `logs/processing.log` for error messages
2. Verify all dependencies: `pip freeze`
3. Ensure FFmpeg accessible: `ffmpeg -version`
4. Try smaller test video first
5. Check disk space: `df -h`
6. Check RAM: `free -h` (Linux) or Activity Monitor (Mac)

---

## 🎉 CONGRATULATIONS!

You now have a production-ready YouTube video analysis system!

**Next:** Run your first video analysis! 🚀

```bash
python main.py "https://youtube.com/watch?v=your_video_url"
```

Happy analyzing! 📊
