import subprocess
import json
import os
import config

def get_video_dimensions(video_path):
    """
    Queries video width and height using ffprobe.
    Returns (width, height) as integers, or (1920, 1080) as a safe fallback.
    """
    try:
        command = [
            "ffprobe",
            "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "json",
            video_path
        ]
        
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, text=True)
        data = json.loads(result.stdout)
        
        if "streams" in data and len(data["streams"]) > 0:
            width = int(data["streams"][0]["width"])
            height = int(data["streams"][0]["height"])
            return width, height
    except Exception as e:
        print(f"[Warning] Failed to query video dimensions via ffprobe: {e}. Using 1920x1080 default.")
        
    return 1920, 1080

def build_filter_graph(video_path, blur_bg=None, focal_point=0.5, subtitle_path=None):
    """
    Constructs the ffmpeg video filter graph string based on aspect ratio,
    background blurring option, crop focal point, and subtitles.
    Supports dynamic output aspect ratios (vertical, landscape, square).
    
    Returns the complete ffmpeg -vf or -filter_complex argument string.
    """
    if blur_bg is None:
        blur_bg = config.BLUR_BACKGROUND
        
    w_in, h_in = get_video_dimensions(video_path)
    w_out, h_out = config.OUTPUT_RESOLUTION
    
    # Calculate aspect ratios
    aspect_in = w_in / h_in
    aspect_out = w_out / h_out
    
    filters = []
    
    # Special optimization: If input aspect ratio perfectly matches output aspect ratio,
    # we don't need any complex cropping or blurring, just scale to output resolution!
    if abs(aspect_in - aspect_out) < 0.02:
        scale_filter = f"scale={w_out}:{h_out}"
        filters.append(scale_filter)
        if subtitle_path:
            safe_sub_path = subtitle_path.replace("\\", "/")
            filters.append(f"subtitles='{safe_sub_path}'")
        return ",".join(filters), False
        
    if blur_bg:
        # 1. BLURRED LETTERBOX BACKGROUND GRAPH (Dynamic Resolutions)
        # Background: Scale to fill output resolution, crop to output, apply boxblur.
        bg_scale_crop_blur = f"scale={w_out}:{h_out}:force_original_aspect_ratio=increase,crop={w_out}:{h_out},boxblur=20:5"
        
        # Foreground:
        # If input is wider than output container: fit to width (letterbox top/bottom)
        # If input is taller than output container: fit to height (pillarbox sides)
        if aspect_in >= aspect_out:
            fg_scale = f"scale={w_out}:-2"
            overlay_pos = "y=(H-h)/2"
        else:
            fg_scale = f"scale=-2:{h_out}"
            overlay_pos = "x=(W-w)/2"
            
        filter_graph = (
            f"[0:v]{bg_scale_crop_blur}[bg];"
            f"[0:v]{fg_scale}[fg];"
            f"[bg][fg]overlay={overlay_pos}"
        )
        
        # If subtitles are requested, we chain them after the overlay
        if subtitle_path:
            # Convert to relative path to bypass Windows drive letter colon delimiter bug in FFmpeg
            if os.path.isabs(subtitle_path):
                rel_path = os.path.relpath(subtitle_path, os.getcwd())
            else:
                rel_path = subtitle_path
            safe_sub_path = rel_path.replace("\\", "/")
            filter_graph += f",subtitles='{safe_sub_path}'"
            
        return filter_graph, True # True means it's a -filter_complex graph
        
    else:
        # 2. CENTER-CROP OR FOCAL POINT CROP GRAPH
        # We crop the original video to the target aspect ratio, then scale to w_out x h_out.
        if aspect_in >= aspect_out:
            # Video is wider than target aspect ratio
            crop_h = h_in
            crop_w = int(h_in * aspect_out)
            
            # Use focal point (0.0 = left/top, 0.5 = center, 1.0 = right/bottom)
            x_offset = int((w_in - crop_w) * focal_point)
            x_offset = max(0, min(w_in - crop_w, x_offset))
            y_offset = 0
        else:
            # Video is taller than target aspect ratio
            crop_w = w_in
            crop_h = int(w_in / aspect_out)
            
            x_offset = 0
            y_offset = int((h_in - crop_h) * 0.5)
            y_offset = max(0, min(h_in - crop_h, y_offset))
            
        crop_filter = f"crop={crop_w}:{crop_h}:{x_offset}:{y_offset}"
        scale_filter = f"scale={w_out}:{h_out}"
        
        filters.append(crop_filter)
        filters.append(scale_filter)
        
        if subtitle_path:
            # Convert to relative path to bypass Windows drive letter colon delimiter bug in FFmpeg
            if os.path.isabs(subtitle_path):
                rel_path = os.path.relpath(subtitle_path, os.getcwd())
            else:
                rel_path = subtitle_path
            safe_sub_path = rel_path.replace("\\", "/")
            filters.append(f"subtitles='{safe_sub_path}'")
            
        filter_graph = ",".join(filters)
        return filter_graph, False # False means it's a simple -vf (video filter) graph
