import os
import re
import config

# Attempt to import whisper. We'll handle ImportErrors gracefully inside functions
try:
    import whisper
except ImportError:
    whisper = None

def format_ass_time(seconds):
    """Converts seconds (float) to ASS time format: H:MM:SS.cs"""
    if seconds < 0:
        seconds = 0.0
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centiseconds = int(round((seconds % 1) * 100))
    
    # Handle overflow
    if centiseconds >= 100:
        secs += centiseconds // 100
        centiseconds = centiseconds % 100
    if secs >= 60:
        minutes += secs // 60
        secs = secs % 60
    if minutes >= 60:
        hours += minutes // 60
        minutes = minutes % 60
        
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"

def color_to_ass(color_str):
    """
    Converts common color names or hex RGB colors to ASS ABGR format (&H00BBGGRR).
    """
    color_str = color_str.strip().lower()
    
    # Map common colors
    color_map = {
        "white": "&H00FFFFFF",
        "yellow": "&H0000FFFF",
        "cyan": "&H00FFFF00",
        "red": "&H000000FF",
        "green": "&H0000FF00",
        "blue": "&H00FF0000",
        "magenta": "&H00FF00FF",
        "black": "&H00000000",
    }
    
    if color_str in color_map:
        return color_map[color_str]
        
    # Handle hex formats (e.g. #FFCC00 or FFCC00)
    hex_pattern = re.match(r"^#?([0-9a-f]{6})$", color_str)
    if hex_pattern:
        hex_val = hex_pattern.group(1)
        r = hex_val[0:2]
        g = hex_val[2:4]
        b = hex_val[4:6]
        # ASS is ABGR (Alpha Blue Green Red) -> &H00BBGGRR
        return f"&H00{b.upper()}{g.upper()}{r.upper()}"
        
    # Default to white
    return "&H00FFFFFF"

def generate_subtitles(video_clip_path, output_ass_path, model_name=None, preset_name=None):
    """
    Transcribes the video_clip_path using Whisper and generates a styled ASS subtitle file.
    Supports preset styles like 'viral_yellow', 'viral_cyan', 'classic_white', 'minimal_dark'.
    
    Returns True if subtitles were successfully generated, False otherwise.
    """
    if whisper is None:
        print("[Warning] openai-whisper is not installed. Skipping subtitle generation.")
        return False
        
    if preset_name is None:
        preset_name = config.SUBTITLE_STYLE_PRESET
        
    if preset_name == "none":
        print("[Captioner] Subtitles disabled by style preset selection.")
        return False
        
    preset = config.SUBTITLE_PRESETS.get(preset_name, config.SUBTITLE_PRESETS["classic_white"])
    max_words = preset.get("max_words", 3)
    uppercase = preset.get("uppercase", False)
    
    if model_name is None:
        model_name = config.WHISPER_MODEL
        
    print(f"[Captioner] Loading Whisper model '{model_name}' (this may take a moment)...")
    try:
        model = whisper.load_model(model_name)
    except Exception as e:
        print(f"[Warning] Failed to load Whisper model '{model_name}': {e}")
        return False
        
    print(f"[Captioner] Transcribing video clip '{os.path.basename(video_clip_path)}'...")
    try:
        # We request word_timestamps to allow fast-paced, highly engaging viral shorts captions!
        result = model.transcribe(video_clip_path, word_timestamps=True)
    except Exception as e:
        print(f"[Warning] Whisper transcription failed: {e}")
        return False

    segments = result.get("segments", [])
    if not segments:
        print("[Warning] No speech or captions detected in this clip.")
        return False

    # Collect subtitle chunks
    sub_chunks = []
    
    # We process each segment. If word-level timestamps are available, we group them into
    # short phrases of max_words. Otherwise, we break segment text into small chunks proportionally.
    for seg in segments:
        words = seg.get("words", [])
        
        if words:
            # Group words into small clusters (max_words or max 22 characters)
            current_words = []
            current_len = 0
            
            for w_info in words:
                w_text = w_info["word"].strip()
                w_start = w_info["start"]
                w_end = w_info["end"]
                
                # Exclude completely empty words
                if not w_text:
                    continue
                    
                current_words.append(w_info)
                current_len += len(w_text) + 1 # +1 for space
                
                # Check if we should flush this chunk
                if len(current_words) >= max_words or current_len >= 22:
                    c_start = current_words[0]["start"]
                    c_end = current_words[-1]["end"]
                    c_text = " ".join([item["word"].strip() for item in current_words])
                    if uppercase:
                        c_text = c_text.upper()
                    
                    sub_chunks.append({
                        "start": c_start,
                        "end": c_end,
                        "text": c_text
                    })
                    current_words = []
                    current_len = 0
                    
            # Flush any remaining words
            if current_words:
                c_start = current_words[0]["start"]
                c_end = current_words[-1]["end"]
                c_text = " ".join([item["word"].strip() for item in current_words])
                if uppercase:
                    c_text = c_text.upper()
                sub_chunks.append({
                    "start": c_start,
                    "end": c_end,
                    "text": c_text
                })
        else:
            # Fallback when word_timestamps are not present: split the text segment-wise
            seg_text = seg["text"].strip()
            if not seg_text:
                continue
                
            seg_start = seg["start"]
            seg_end = seg["end"]
            seg_dur = seg_end - seg_start
            
            words_fallback = seg_text.split()
            
            # If the segment is short, keep it as is
            if len(words_fallback) <= max_words:
                c_text = seg_text
                if uppercase:
                    c_text = c_text.upper()
                sub_chunks.append({
                    "start": seg_start,
                    "end": seg_end,
                    "text": c_text
                })
            else:
                # Group text into max_words chunks and divide segment duration proportionally
                num_chunks = (len(words_fallback) + max_words - 1) // max_words
                time_per_chunk = seg_dur / num_chunks
                
                for i in range(num_chunks):
                    chunk_words = words_fallback[i*max_words : (i+1)*max_words]
                    c_start = seg_start + i * time_per_chunk
                    c_end = min(seg_end, c_start + time_per_chunk)
                    c_text = " ".join(chunk_words)
                    if uppercase:
                        c_text = c_text.upper()
                    
                    sub_chunks.append({
                        "start": c_start,
                        "end": c_end,
                        "text": c_text
                    })

    # 3. Format ASS Style properties
    font_name = preset.get("fontname", "Arial")
    font_size = preset.get("fontsize", 72)
    primary_col = color_to_ass(preset.get("primary_color", "white"))
    outline_col = color_to_ass(preset.get("outline_color", "black"))
    outline_val = preset.get("outline", 4)
    alignment_val = preset.get("alignment", 2)
    margin_v = preset.get("margin_v", 320)
    bold_val = -1 if preset.get("bold", True) else 0
    border_style = preset.get("border_style", 1)  # 1 = outline, 3 = opaque box
    back_col = preset.get("back_color", "&H00000000")
    
    # Check output aspect ratio to adapt font sizes and margins!
    # For horizontal 16:9 (1920x1080), a MarginV of 450 would be off screen!
    # Let's adjust MarginV based on config.OUTPUT_RESOLUTION's height.
    res_h = config.OUTPUT_RESOLUTION[1]
    res_w = config.OUTPUT_RESOLUTION[0]
    
    # Scale margin dynamically
    scale_factor = res_h / 1920.0
    adjusted_margin_v = int(margin_v * scale_factor)
    adjusted_font_size = int(font_size * (res_w / 1080.0))
    
    # Prevent font size from becoming too small or large
    adjusted_font_size = max(24, min(120, adjusted_font_size))
    adjusted_margin_v = max(20, min(res_h - 50, adjusted_margin_v))
    
    try:
        with open(output_ass_path, "w", encoding="utf-8") as f:
            # Script Info
            f.write("[Script Info]\n")
            f.write("ScriptType: v4.00+\n")
            f.write(f"PlayResX: {res_w}\n")
            f.write(f"PlayResY: {res_h}\n")
            f.write("WrapStyle: 0\n\n")
            
            # Styles section
            f.write("[V4+ Styles]\n")
            f.write("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
            f.write(f"Style: Default,{font_name},{adjusted_font_size},{primary_col},&H000000FF,{outline_col},{back_col},{bold_val},0,0,0,100,100,0,0,{border_style},{outline_val},0,{alignment_val},10,10,{adjusted_margin_v},1\n\n")
            
            # Events section (Dialogues)
            f.write("[Events]\n")
            f.write("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
            
            for chunk in sub_chunks:
                start_str = format_ass_time(chunk["start"])
                end_str = format_ass_time(chunk["end"])
                # We double-escape commas if any in text to prevent ASS format parsing errors
                text_clean = chunk["text"].replace(",", "、")
                f.write(f"Dialogue: 0,{start_str},{end_str},Default,,0,0,0,,{text_clean}\n")
                
        print(f"[Captioner] Generated ASS subtitles ('{preset_name}' style): '{output_ass_path}' ({len(sub_chunks)} styled entries).")
        return True
        
    except Exception as e:
        print(f"[Warning] Failed to write ASS subtitle file: {e}")
        return False
