import os
import sys
import shutil
import argparse
import time

import config
import analyser
import clipper
import captioner
import exporter

def verify_ffmpeg():
    """
    Checks if ffmpeg and ffprobe are available in the system PATH.
    If not, prints a helpful step-by-step setup guide and exits gracefully.
    """
    ffmpeg_found = shutil.which("ffmpeg") is not None
    ffprobe_found = shutil.which("ffprobe") is not None
    
    if not (ffmpeg_found and ffprobe_found):
        print("=" * 70)
        print(" [ERROR] SYSTEM DEPENDENCY MISSING: FFmpeg or FFprobe Not Found")
        print("=" * 70)
        print("This application requires FFmpeg and FFprobe to perform high-performance")
        print("video cropping, blurring, audio analysis, and subtitle rendering.")
        print("\nHere is how you can install them quickly:")
        print("-" * 70)
        print(" Windows (Run PowerShell as Administrator):")
        print("   Option A: winget install Gyan.FFmpeg")
        print("   Option B: choco install ffmpeg")
        print("   Option C: Download from https://ffmpeg.org/download.html")
        print("             and add the 'bin' folder to your System Environment Variables.")
        print("-" * 70)
        print(" macOS (Using Homebrew):")
        print("   brew install ffmpeg")
        print("-" * 70)
        print(" Linux (Ubuntu/Debian):")
        print("   sudo apt update && sudo apt install -y ffmpeg")
        print("=" * 70)
        print("Please install FFmpeg and restart your terminal. Exiting gracefully.")
        sys.exit(0)

def main():
    # 1. Dynamically check if we should run in GUI mode
    # If no arguments are passed, or --gui flag is present, launch tkinter desktop suite
    if len(sys.argv) == 1 or "--gui" in sys.argv:
        try:
            # We import gui dynamically to avoid importing Tkinter on headless environments
            import gui
            gui.launch_gui()
            return
        except Exception as e:
            print(f"[Warning] Failed to launch GUI: {e}. Falling back to CLI mode.")

    # 2. Verify FFmpeg is installed for headless CLI mode
    verify_ffmpeg()

    # 3. Setup Argument Parser
    parser = argparse.ArgumentParser(
        description="YouTube Shorts Maker - Turn horizontal videos into vertical Shorts clips automatically.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument(
        "--input", "-i",
        required=True,
        help="Path to the input video file (MP4, MOV, or MKV)."
    )
    parser.add_argument(
        "--output-dir", "-o",
        help="Directory to save the generated Shorts (defaults to standard output folder)."
    )
    parser.add_argument(
        "--model", "-m",
        default=config.WHISPER_MODEL,
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model size to use for transcription."
    )
    parser.add_argument(
        "--clips", "-c",
        type=int,
        default=config.MAX_CLIPS_TO_GENERATE,
        help="Maximum number of Shorts clips to generate."
    )
    parser.add_argument(
        "--min-duration",
        type=int,
        default=config.MIN_CLIP_DURATION,
        help="Minimum clip duration in seconds."
    )
    parser.add_argument(
        "--max-duration",
        type=int,
        default=config.MAX_CLIP_DURATION,
        help="Maximum clip duration in seconds."
    )
    parser.add_argument(
        "--focal-point", "-f",
        type=float,
        default=0.5,
        help="Focal point for crop reframing (0.0=left, 0.5=center, 1.0=right)."
    )
    parser.add_argument(
        "--no-blur",
        action="store_true",
        help="Disable blurred letterbox background and use a vertical center-crop instead."
    )
    parser.add_argument(
        "--style", "-s",
        default=config.SUBTITLE_STYLE_PRESET,
        choices=["viral_yellow", "viral_cyan", "classic_white", "minimal_dark", "none"],
        help="Subtitle styling preset to use."
    )
    
    args = parser.parse_args()

    # 3. Validate input file
    input_path = os.path.abspath(args.input)
    if not os.path.exists(input_path):
        print(f"[Error] The input file '{args.input}' does not exist.")
        sys.exit(1)
        
    _, ext = os.path.splitext(input_path.lower())
    if ext not in [".mp4", ".mov", ".mkv"]:
        print(f"[Error] Unsupported format '{ext}'. Supported formats: .mp4, .mov, .mkv")
        sys.exit(1)

    # 4. Apply CLI overrides to configuration
    if args.no_blur:
        config.BLUR_BACKGROUND = False
    if args.output_dir:
        config.OUTPUT_DIR = os.path.abspath(args.output_dir)
        
    config.MIN_CLIP_DURATION = args.min_duration
    config.MAX_CLIP_DURATION = args.max_duration
    config.WHISPER_MODEL = args.model
    config.MAX_CLIPS_TO_GENERATE = args.clips
    config.SUBTITLE_STYLE_PRESET = args.style
    
    # 5. Initialize output and temporary directories
    config.initialize_directories()
    
    print("\n" + "=" * 50)
    print("        STARTING YOUTUBE SHORTS MAKER")
    print("=" * 50)
    print(f" Input Video: {input_path}")
    print(f" Output Dir:  {config.OUTPUT_DIR}")
    print(f" Whisper Model: {config.WHISPER_MODEL}")
    print(f" Reframe Style: {'Center-Crop (no blur)' if not config.BLUR_BACKGROUND else 'Blurred Background Letterbox'}")
    print(f" Range:         {config.MIN_CLIP_DURATION}s to {config.MAX_CLIP_DURATION}s (Max {config.MAX_CLIPS_TO_GENERATE} clips)")
    print("=" * 50 + "\n")

    start_process_time = time.time()

    # 6. Analyze video to find the best segments
    segments = analyser.find_best_segments(input_path, max_clips=config.MAX_CLIPS_TO_GENERATE)
    
    if not segments:
        print("[Error] No candidate segments could be identified for Shorts. Exiting.")
        sys.exit(1)

    rendered_clips = []
    
    # 7. Process each segment
    for idx, seg in enumerate(segments):
        clip_num = idx + 1
        print(f"\n--- Processing Clip #{clip_num:02d} of {len(segments)} ---")
        
        # Paths for temporary and final outputs
        temp_trimmed_path = os.path.join(config.TEMP_DIR, f"temp_trim_{clip_num:02d}.mp4")
        temp_sub_path = os.path.join(config.TEMP_DIR, f"temp_subs_{clip_num:02d}.ass")
        final_output_path = os.path.join(config.OUTPUT_DIR, f"shorts_clip_{clip_num:02d}.mp4")
        
        # A. Trim the raw candidate segment
        success = clipper.trim_segment(
            input_path=input_path,
            output_path=temp_trimmed_path,
            start_time=seg["start"],
            end_time=seg["end"]
        )
        
        if not success:
            print(f"[Warning] Failed to trim segment #{clip_num:02d}. Skipping.")
            continue
            
        # B. Transcribe and generate styled subtitles using Whisper
        # We run transcription ONLY on the trimmed sub-clip to optimize speed!
        subtitles_exist = captioner.generate_subtitles(
            video_clip_path=temp_trimmed_path,
            output_ass_path=temp_sub_path,
            model_name=config.WHISPER_MODEL
        )
        
        sub_path_for_renderer = temp_sub_path if subtitles_exist else None
        if not subtitles_exist:
            print(f"[Warning] Proceeding to export Clip #{clip_num:02d} without burned-in captions.")
            
        # C. Reframe, burn subtitles, and render final vertical short
        render_success = exporter.render_short(
            trimmed_clip_path=temp_trimmed_path,
            output_path=final_output_path,
            blur_bg=config.BLUR_BACKGROUND,
            focal_point=args.focal_point,
            subtitle_path=sub_path_for_renderer
        )
        
        if render_success:
            clip_dur = seg["end"] - seg["start"]
            rendered_clips.append({
                "filename": os.path.basename(final_output_path),
                "duration": f"{clip_dur:.2f}s",
                "range": f"{seg['start']:.2f}s - {seg['end']:.2f}s"
            })
            print(f"[Success] Exported: '{os.path.basename(final_output_path)}' ({clip_dur:.2f}s)")
        else:
            print(f"[Error] Failed to render final clip #{clip_num:02d}.")

    # 8. Clean up all temporary files
    print("\n[Cleanup] Cleaning up temporary working files...")
    if os.path.exists(config.TEMP_DIR):
        for f in os.listdir(config.TEMP_DIR):
            f_path = os.path.join(config.TEMP_DIR, f)
            try:
                if os.path.isfile(f_path):
                    os.remove(f_path)
            except Exception as e:
                print(f"[Warning] Failed to delete temp file {f}: {e}")
                
    # 9. Print execution summary
    total_time = time.time() - start_process_time
    print("\n" + "=" * 50)
    print("                 PROCESS SUMMARY")
    print("=" * 50)
    print(f"Total time elapsed:  {total_time:.2f} seconds")
    print(f"Shorts Clips Made:   {len(rendered_clips)}")
    print("-" * 50)
    
    if rendered_clips:
        for clip in rendered_clips:
            print(f" - {clip['filename']} (Duration: {clip['duration']}, Segment: {clip['range']})")
        print("\nAll files exported successfully to:")
        print(f" -> {config.OUTPUT_DIR}")
    else:
        print("No Clips were generated successfully. Review logs/errors above.")
    print("=" * 50 + "\n")

if __name__ == "__main__":
    main()
