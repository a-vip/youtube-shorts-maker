import subprocess
import os
import framer

def render_short(trimmed_clip_path, output_path, blur_bg=True, focal_point=0.5, subtitle_path=None):
    """
    Renders the final vertical video clip by applying reframing (crop or blur)
    and burning in subtitles (if available).
    
    Returns True if rendering succeeded, False otherwise.
    """
    try:
        # 1. Build the filter graph
        filter_graph, is_complex = framer.build_filter_graph(
            video_path=trimmed_clip_path,
            blur_bg=blur_bg,
            focal_point=focal_point,
            subtitle_path=subtitle_path
        )
        
        # 2. Build the ffmpeg command
        command = ["ffmpeg", "-y", "-i", trimmed_clip_path]
        
        if is_complex:
            # For complex filter graphs (blurred background + overlay + optional subtitles),
            # we label the output [vout] and map it explicitly.
            # We also map the audio stream optionally (using 0:a?) to handle silent videos gracefully.
            labeled_graph = filter_graph + "[vout]"
            command.extend([
                "-filter_complex", labeled_graph,
                "-map", "[vout]",
                "-map", "0:a?"
            ])
        else:
            # For simple filter graphs (center-crop + optional subtitles),
            # we use the standard -vf flag and map video + optional audio.
            command.extend([
                "-vf", filter_graph,
                "-map", "0:v",
                "-map", "0:a?"
            ])
            
        # Add encoding parameters
        command.extend([
            "-c:v", "libx264",         # H.264 video codec
            "-crf", "18",              # Visually lossless quality
            "-preset", "fast",         # Fast encoding
            "-c:a", "aac",             # AAC audio codec
            "-b:a", "192k",            # Audio bitrate
            output_path
        ])
        
        print(f"[Exporter] Rendering final Short: '{os.path.basename(output_path)}'...")
        
        # Run rendering command
        result = subprocess.run(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True
        )
        
        return os.path.exists(output_path)
        
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"[Error] Exporter failed to render clip: {e}")
        return False
