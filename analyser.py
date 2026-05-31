import os
import subprocess
import numpy as np
import librosa
import config

def extract_audio(video_path, output_wav_path):
    """
    Extracts audio from video_path and saves it as a 16kHz mono WAV file.
    Returns True if successful, False otherwise.
    """
    try:
        # Build ffmpeg command to extract audio
        command = [
            "ffmpeg",
            "-y",                   # Overwrite output files
            "-i", video_path,       # Input video
            "-vn",                  # Disable video recording
            "-acodec", "pcm_s16le", # PCM 16-bit little-endian
            "-ar", "16000",         # Sample rate 16000 Hz
            "-ac", "1",             # Mono audio
            output_wav_path
        ]
        
        # Run command, redirecting output to null to keep console clean
        result = subprocess.run(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True
        )
        return os.path.exists(output_wav_path)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"[Warning] Failed to extract audio using FFmpeg: {e}")
        return False

def find_best_segments(video_path, max_clips=None):
    """
    Analyzes the audio of the video file to detect the best candidate segments.
    Aligns segment boundaries with low-energy points (silent pauses) to avoid cutting words.
    
    Returns a list of dictionaries with 'start' and 'end' keys in seconds.
    """
    if max_clips is None:
        max_clips = config.MAX_CLIPS_TO_GENERATE

    temp_wav = os.path.join(config.TEMP_DIR, "temp_full_audio.wav")
    
    # 1. Extract audio from video
    print("[Analyser] Extracting audio for analysis...")
    if not extract_audio(video_path, temp_wav):
        print("[Analyser] Audio extraction failed. Defaulting to full video clip or standard slicing.")
        return []

    # 2. Load audio with librosa
    try:
        print("[Analyser] Loading audio track into memory...")
        y, sr = librosa.load(temp_wav, sr=16000)
    except Exception as e:
        print(f"[Analyser] Librosa failed to load audio: {e}")
        # Clean up
        if os.path.exists(temp_wav):
            try: os.remove(temp_wav)
            except: pass
        return []

    duration = librosa.get_duration(y=y, sr=sr)
    print(f"[Analyser] Video duration: {duration:.2f} seconds.")

    # Fallback: if video is already shorter than max clip duration, just return the whole video
    if duration <= config.MAX_CLIP_DURATION:
        print(f"[Analyser] Video is already under {config.MAX_CLIP_DURATION} seconds. Slicing not needed.")
        if os.path.exists(temp_wav):
            try: os.remove(temp_wav)
            except: pass
        return [{"start": 0.0, "end": duration}]

    # 3. Calculate audio energy (RMS)
    print("[Analyser] Analyzing audio energy patterns...")
    hop_length = 512
    rms = librosa.feature.rms(y=y, hop_length=hop_length)[0]
    
    # Convert frames to time
    times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop_length)

    # 4. Sliding window search
    # We will search for clips of default length (e.g. 40 seconds)
    window_length = 40.0  # target duration
    step_length = 5.0    # slide step
    
    candidates = []
    
    # We iterate across the timeline
    start_t = 0.0
    while start_t + window_length <= duration:
        end_t = start_t + window_length
        
        # Get frame indices corresponding to this window
        mask = (times >= start_t) & (times <= end_t)
        window_rms = rms[mask]
        
        if len(window_rms) > 0:
            # Composite engagement score:
            # Higher average energy = more speaking/action.
            # Lower standard deviation = more consistent volume (fewer long quiet pauses in the middle of the clip).
            mean_energy = np.mean(window_rms)
            std_energy = np.std(window_rms)
            
            score = mean_energy - 0.15 * std_energy
            candidates.append({
                "raw_start": start_t,
                "raw_end": end_t,
                "score": float(score)
            })
            
        start_t += step_length

    # If no candidates found, return a default clip from start
    if not candidates:
        if os.path.exists(temp_wav):
            try: os.remove(temp_wav)
            except: pass
        return [{"start": 0.0, "end": min(duration, config.MAX_CLIP_DURATION)}]

    # Sort candidates by score in descending order
    candidates.sort(key=lambda x: x["score"], reverse=True)

    # 5. Smart Silent-Boundary Alignment & Overlap Filtering
    selected_segments = []
    
    def find_local_minimum_energy(center_time, search_range=2.0):
        """Finds the timestamp near center_time with the lowest audio energy."""
        start_search = max(0.0, center_time - search_range)
        end_search = min(duration, center_time + search_range)
        
        search_mask = (times >= start_search) & (times <= end_search)
        search_times = times[search_mask]
        search_rms = rms[search_mask]
        
        if len(search_rms) > 0:
            min_idx = np.argmin(search_rms)
            return float(search_times[min_idx])
        return float(center_time)

    for cand in candidates:
        # Check overlap with already selected segments
        raw_s = cand["raw_start"]
        raw_e = cand["raw_end"]
        
        # Skip if it overlaps significantly with any selected segment
        has_overlap = False
        for sel in selected_segments:
            # Calculate intersection
            overlap_start = max(raw_s, sel["start"])
            overlap_end = min(raw_e, sel["end"])
            if overlap_end > overlap_start:
                intersection_len = overlap_end - overlap_start
                # If overlap exceeds 15% of the clip duration, reject
                if intersection_len / window_length > 0.15:
                    has_overlap = True
                    break
        
        if has_overlap:
            continue

        # Align start and end times to nearby local energy minima (pauses in speech)
        aligned_s = find_local_minimum_energy(raw_s, search_range=2.0)
        aligned_e = find_local_minimum_energy(raw_e, search_range=2.0)
        
        # Ensure duration is valid
        clip_dur = aligned_e - aligned_s
        if clip_dur < config.MIN_CLIP_DURATION:
            # If too short, revert to raw values
            aligned_s = raw_s
            aligned_e = raw_e
            clip_dur = aligned_e - aligned_s
            
        if clip_dur > config.MAX_CLIP_DURATION:
            # If too long, trim the end
            aligned_e = aligned_s + config.MAX_CLIP_DURATION
            
        selected_segments.append({
            "start": round(aligned_s, 2),
            "end": round(aligned_e, 2),
            "score": cand["score"]
        })
        
        if len(selected_segments) >= max_clips:
            break

    # Sort selected segments chronologically for orderly export
    selected_segments.sort(key=lambda x: x["start"])

    print(f"[Analyser] Identified {len(selected_segments)} high-quality, pause-aligned clips:")
    for idx, seg in enumerate(selected_segments):
        seg_dur = seg["end"] - seg["start"]
        print(f"  Short #{idx+1:02d}: {seg['start']:.2f}s to {seg['end']:.2f}s (Duration: {seg_dur:.2f}s, Score: {seg['score']:.4f})")

    # Clean up temp wave file
    if os.path.exists(temp_wav):
        try: os.remove(temp_wav)
        except Exception as e:
            print(f"[Warning] Could not remove temp wav file: {e}")

    return selected_segments
