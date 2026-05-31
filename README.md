# YouTube Shorts Maker 🎥🚀

**YouTube Shorts Maker** is an automated Python application designed to transform standard horizontal landscape videos (MP4, MOV, MKV) into vertical (9:16) H.264 MP4 clips optimized for YouTube Shorts, Instagram Reels, and TikTok. 

It automatically analyzes the audio track for high engagement, slices the video into under-60-second clips, reframes the video (with a dynamic blur-letterbox or cropped style), transcribes the audio using OpenAI's Whisper, and burns in highly engaging, fast-paced, stylized subtitles!

---

## Features ✨
1. **Intelligent Segment Detection**: Extracts audio and computes the Root Mean Square (RMS) energy patterns using `librosa` to find the most active, high-intensity scenes.
2. **Speech-Aware Slicing**: Automatically aligns clip boundaries to nearby silent pauses to avoid cutting off words or sentences mid-air.
3. **9:16 Vertical Reframing**:
   - **Blurred Background (Default)**: Keeps the full original video scaled center and overlays it onto a heavily blurred, full-screen background.
   - **Center-Crop**: Performs mathematical crop calculations to center-crop the video to 9:16 or adjusts position using a customized horizontal focal point.
4. **Fast-Paced Shorts Captions**: Transcribes speech using Whisper and groups words into dynamic 1-3 word high-visibility phrases burned directly into the bottom-third of the frame.
5. **Ultra-Optimized Workflow**: Runs audio analysis and trimming *first*, and transcribes *only* the sliced 30-50s clips. This reduces CPU transcription time by up to 95%!
6. **Graceful Fallbacks**: If Whisper is unavailable or fails, it still renders and exports the reframed vertical clips and prints a warning.

---

## Prerequisites 🛠️

Before running the application, you need to install:
1. **Python 3.10+**
2. **FFmpeg & FFprobe**: Essential system libraries for video decoding, filtering, and subtitle rendering.

### Installing FFmpeg

#### 🔹 Windows (Using PowerShell as Administrator)
The simplest way is via `winget` or `chocolatey`:
```powershell
# Using Winget
winget install Gyan.FFmpeg

# Using Chocolatey
choco install ffmpeg
```
*Alternatively, download from [FFmpeg.org](https://ffmpeg.org/download.html), extract it, and add the `/bin` directory to your System Environment Path.*

#### 🔹 macOS
Using Homebrew:
```bash
brew install ffmpeg
```

#### 🔹 Linux (Ubuntu/Debian)
```bash
sudo apt update && sudo apt install -y ffmpeg
```

---

## Installation 📦

1. Clone or copy the isolated `youtube-shorts-maker` project directory.
2. Navigate into the directory and create a virtual environment (optional but recommended):
```bash
python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
# macOS/Linux
source venv/bin/activate
```
3. Install all dependencies:
```bash
pip install -r requirements.txt
```

---

## Usage 🚀

YouTube Shorts Maker supports both a **gorgeous Desktop GUI** and a high-performance **headless CLI**.

### 🖥️ A. Desktop GUI Mode (Default)
To launch the desktop interface, simply execute the main script without any arguments (or double-click it):
```bash
python main.py
```
*(Or specify `--gui` explicitly: `python main.py --gui`)*

The GUI features:
- **File & Folder Pickers**: Select your horizontal source video and designate any custom output folder.
- **Platform Presets**: Instantly switch output canvas aspect ratios for standard widescreen, vertical shorts, or square posts.
- **Viral Subtitle Styles**: Select curated viral font and color schemes (like high-impact yellow or neon green).
- **Processing Sliders**: Tune durations, focal points, and maximum generated clips in real-time.
- **Async Execution**: The pipeline runs in a separate background thread, keeping the GUI perfectly responsive.
- **Real-Time Console Log**: Captures and redirects all detailed processing prints directly into a built-in terminal console.

### 💻 B. Headless CLI Mode
To run in headless or batch CLI mode, supply arguments such as `--input`:
```bash
python main.py --input path/to/your/video.mp4
```

### CLI Command Options

| Argument | Short | Description | Default |
| :--- | :--- | :--- | :--- |
| `--input` | `-i` | **(Required)** Path to input MP4, MOV, or MKV video file. | N/A |
| `--output-dir`| `-o` | Custom directory to save the output clips. | `./output/` |
| `--model` | `-m` | Whisper model size to use (`tiny`, `base`, `small`, `medium`, `large`). | `base` |
| `--clips` | `-c` | Maximum number of Shorts clips to generate. | `5` |
| `--min-duration`| | Minimum clip length in seconds. | `15` |
| `--max-duration`| | Maximum clip length in seconds. | `58` |
| `--focal-point` | `-f` | Horizontal position for cropped reframing (`0.0`=left/top, `0.5`=center, `1.0`=right/bottom). | `0.5` |
| `--no-blur` | | Disable blurred background and use center-cropping instead. | `False` |
| `--style` | `-s` | Subtitle styling preset (`viral_yellow`, `viral_cyan`, `classic_white`, `minimal_dark`, `none`). | `viral_yellow` |

#### Examples:
```bash
# Generate vertical center-cropping instead of blurred side-bars:
python main.py -i video.mp4 --no-blur

# Use the high-impact "Viral Cyan" subtitles:
python main.py -i video.mp4 -s viral_cyan

# Generate only 2 clips using the lightning-fast 'tiny' Whisper model:
python main.py -i video.mp4 -c 2 -m tiny -s classic_white
```

---

## Platform Presets 📏
You can dynamically target different platforms by choosing preset resolutions:
1. **`9:16 Vertical (1080x1920)`**: Optimized for YouTube Shorts, Instagram Reels, and TikTok. Fits horizontal video centered over a blurred background.
2. **`16:9 Landscape (1920x1080)`**: Optimized for standard widescreen YouTube and Vimeo.
3. **`1:1 Square (1080x1080)`**: Optimized for Instagram Feed, Facebook Posts, and LinkedIn.

---

## Subtitle Styling Presets (Viral Styles) 🗣️✨
Our subtitle engine generates fast-paced, high-retention text using specialized styles:
- **`viral_yellow` (Viral Yellow 🔥)**: Impact font, bold uppercase yellow text, heavy black outline, rapid 1-2 words per frame. Positioned slightly higher for thumb readability.
- **`viral_cyan` (Viral Green ⚡)**: Trebuchet MS, bold uppercase neon-cyan text, heavy black outline, 1-2 words per frame.
- **`classic_white` (Classic White 🎬)**: Arial, white text, clean black outline, moderate 3-4 words per frame in bottom third.
- **`minimal_dark` (Minimalist Dark 📱)**: Segoe UI, white text, wrapped in a translucent, rounded dark box background. Excellent for high-contrast minimalism.
- **`none` (No Subtitles ❌)**: Completely disables subtitle rendering and speeds up exports.

---

## Whisper Model Tradeoffs 🧠

The `--model` flag controls the size of the Whisper speech-to-text model. Larger models are more accurate but consume significantly more time and memory (especially on CPU).

| Model Size | Parameters | English Accuracy | CPU Speed | VRAM Required | Recommended For |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`tiny`** | 39 M | Good | ⚡ Lightning Fast | ~1 GB | Quick drafts, testing, standard speaking voices |
| **`base`** | 74 M | Great | 🚀 Fast (Default) | ~1 GB | **Best balance** of speed and transcription quality |
| **`small`**| 244 M | Excellent | 🐢 Slow | ~2 GB | Accent-heavy speaking, low-quality audio |
| **`medium`**| 769 M | Superior | 🐌 Very Slow | ~5 GB | Highly complex audio (background noise/music) |
| **`large`**| 1550 M | State-of-the-Art | 💤 Extremely Slow | ~10 GB | Precise multi-lingual or technical dialogue |

---

## Configuration Settings ⚙️

You can modify the default style, rendering properties, and limits directly inside [config.py](file:///c:/AI_Workspace/Obsidian/Avi/youtube-shorts-maker/config.py):

*   **`MAX_CLIP_DURATION = 58`**: Keeps clips within YouTube's 60-second limit for Shorts.
*   **`MIN_CLIP_DURATION = 15`**: Ensures clips contain enough substance.
*   **`CAPTION_FONT_SIZE = 72`**: Perfect size for mobile readability on a 1080x1920 canvas.
*   **`CAPTION_COLOR = "white"`**: Text fill color (maps to ASS styles).
*   **`CAPTION_OUTLINE = True`**: Enables a thick, clean black outline behind the white text for contrast on any background.
*   **`BLUR_BACKGROUND = True`**: Controls whether to overlay on blurred letterboxing or crop.

---

## Troubleshooting 🔍
*   **"FFmpeg or FFprobe Not Found"**: Verify you restarted your terminal after installing FFmpeg so your environment variables could refresh.
*   **OutOfMemoryError**: If you choose `medium` or `large` models, PyTorch might run out of memory on a CPU. Switch to the `base` or `tiny` model instead.

---

## 👨‍💻 About the Creator
This suite was built and designed by **Avi Perera**.
- 🌐 **Personal Website**: [aviperera.com](https://aviperera.com)
- 🚀 **Projects & SaaS**: [sovdash.com](https://sovdash.com) (Sovereign Intel Platform)

---

## 💖 Support the Project
If this tool has saved you hours of video editing or helped you launch your YouTube channel, consider showing your support:

*   ☕ **Buy Me a Coffee**: [buymeacoffee.com/aviperera](https://www.buymeacoffee.com/aviperera)
*   🎗️ **Patreon**: [patreon.com/aviperera](https://www.patreon.com/aviperera)
*   ⭐ **GitHub Sponsors**: Sponsor directly on [GitHub](https://github.com/sponsors/avi-perera) or star this repository!

