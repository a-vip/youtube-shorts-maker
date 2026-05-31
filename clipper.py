import subprocess
import os

def trim_segment(input_path, output_path, start_time, end_time):
    """
    Cuts a segment from input_path between start_time and end_time (in seconds)
    and saves it to output_path. Re-encodes the segment with high-quality settings
    (CRF 18) to ensure frame-accurate alignment and perfect audio sync.
    
    Returns True if successful, False otherwise.
    """
    try:
        duration = end_time - start_time
        
        # Build ffmpeg command for high-quality, frame-accurate trimming
        command = [
            "ffmpeg",
            "-y",                      # Overwrite output
            "-ss", f"{start_time:.3f}",# Start time (before input for fast seek)
            "-i", input_path,          # Input file
            "-t", f"{duration:.3f}",   # Duration to capture
            "-c:v", "libx264",         # H.264 video codec
            "-crf", "18",              # Visually lossless quality
            "-preset", "fast",         # Encoding speed preset
            "-c:a", "aac",             # AAC audio codec
            "-b:a", "192k",            # Audio bitrate
            output_path
        ]
        
        print(f"[Clipper] Trimming segment: {start_time:.2f}s to {end_time:.2f}s (Duration: {duration:.2f}s)...")
        
        # Run ffmpeg subprocess
        result = subprocess.run(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True
        )
        return os.path.exists(output_path)
        
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"[Error] Clipper failed to trim segment: {e}")
        return False
