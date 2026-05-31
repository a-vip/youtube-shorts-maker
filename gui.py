import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
import time

import config
import analyser
import clipper
import captioner
import exporter
import framer

class LogQueue:
    """Thread-safe queue to pass log messages from pipeline thread to GUI thread."""
    def __init__(self):
        self.queue = queue.Queue()

    def write(self, text):
        self.queue.put(text)

    def flush(self):
        pass

class YouTubeShortsMakerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Shorts Maker")
        self.root.geometry("900x750")
        self.root.minsize(800, 650)
        
        # Initialize log redirection queue
        self.log_queue = LogQueue()
        self.original_stdout = sys.stdout
        self.original_stderr = sys.stderr
        
        # Verify system dependencies (FFmpeg & FFprobe) at boot time
        import shutil
        ffmpeg_found = shutil.which("ffmpeg") is not None
        ffprobe_found = shutil.which("ffprobe") is not None
        self.ffmpeg_available = ffmpeg_found and ffprobe_found
        
        # Pipeline execution variables
        self.is_processing = False
        self.input_video_path = ""
        self.output_directory = config.OUTPUT_DIR
        
        # Apply premium dark theme styling
        self.setup_styles()
        self.create_widgets()
        
        # Disable generation and flag error if system dependencies are missing
        if not self.ffmpeg_available:
            self.action_btn.state(["disabled"])
            self.status_lbl.configure(
                text="[System Error] FFmpeg or FFprobe missing! Please install FFmpeg to run video tasks.",
                foreground="red"
            )
            # Display popup message shortly after window registers
            self.root.after(500, self.show_ffmpeg_missing_warning)
        
        # Start queue poller
        self.root.after(100, self.poll_logs)

    def setup_styles(self):
        """Configure modern, gorgeous dark theme styles using ttk."""
        self.bg_color = "#121212"       # Deep black
        self.card_color = "#1E1E1E"     # Dark charcoal card background
        self.accent_color = "#FF9800"   # Vibrant orange accent
        self.text_color = "#E0E0E0"     # Bright gray text
        self.sub_text_color = "#888888" # Muted gray
        self.button_color = "#2196F3"   # Classic blue button
        self.success_color = "#4CAF50"  # Sleek green for completed status
        
        self.root.configure(bg=self.bg_color)
        
        # Configure TTK styles
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Configure general styles
        self.style.configure(".", bg=self.bg_color, fg=self.text_color)
        self.style.configure("TFrame", background=self.bg_color)
        
        # Card style
        self.style.configure("Card.TFrame", background=self.card_color, relief="flat")
        
        # Labels
        self.style.configure("TLabel", background=self.bg_color, foreground=self.text_color, font=("Segoe UI", 10))
        self.style.configure("Card.TLabel", background=self.card_color, foreground=self.text_color, font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", background=self.bg_color, foreground=self.accent_color, font=("Segoe UI Semibold", 18))
        self.style.configure("Section.TLabel", background=self.card_color, foreground=self.accent_color, font=("Segoe UI Semibold", 12))
        
        # Buttons (Modern flat-ish look)
        self.style.configure("TButton", 
                             background="#333333", 
                             foreground=self.text_color, 
                             borderwidth=0, 
                             focusthickness=0, 
                             padding=(12, 6), 
                             font=("Segoe UI Semibold", 10))
        self.style.map("TButton",
                       background=[("active", "#444444"), ("disabled", "#1E1E1E")],
                       foreground=[("disabled", "#555555")])
                       
        # Primary Action Button Style
        self.style.configure("Action.TButton", 
                             background=self.accent_color, 
                             foreground="#121212", 
                             font=("Segoe UI Semibold", 11, "bold"))
        self.style.map("Action.TButton",
                       background=[("active", "#FFA726"), ("disabled", "#1E1E1E")],
                       foreground=[("disabled", "#555555")])

        # Combobox / Entry dropdowns
        self.style.configure("TCombobox", fieldbackground="#2D2D2D", background="#333333", foreground=self.text_color, borderwidth=0)
        self.style.map("TCombobox", fieldbackground=[("readonly", "#2D2D2D")], selectbackground=[("readonly", "#2D2D2D")], selectforeground=[("readonly", self.text_color)])
        
        # Sliders
        self.style.configure("Horizontal.TScale", background=self.card_color, troughcolor="#2D2D2D", sliderthickness=15)
        
        # Checkbuttons
        self.style.configure("TCheckbutton", background=self.card_color, foreground=self.text_color, font=("Segoe UI", 10))
        self.style.map("TCheckbutton", background=[("active", self.card_color)])

    def create_widgets(self):
        """Builds all UI components inside the Tkinter window."""
        # Top banner
        header_frame = ttk.Frame(self.root, padding=(20, 15, 20, 10))
        header_frame.pack(fill="x")
        
        header_lbl = ttk.Label(header_frame, text="YOUTUBE SHORTS MAKER", style="Header.TLabel")
        header_lbl.pack(side="left")
        
        subtitle_lbl = ttk.Label(header_frame, text="Desktop Suite", font=("Segoe UI Light", 10), foreground=self.sub_text_color)
        subtitle_lbl.pack(side="left", padx=10, pady=7)
        
        # Main container with two columns
        main_container = ttk.Frame(self.root, padding=(15, 0, 15, 10))
        main_container.pack(fill="both", expand=True)
        
        # --- LEFT PANEL: Settings & Presets (Card Frame) ---
        left_panel = ttk.Frame(main_container, style="Card.TFrame", padding=15)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # 1. Video Sourcing Section
        ttk.Label(left_panel, text="1. Sourcing & Storage", style="Section.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        
        # File selector input
        ttk.Label(left_panel, text="Video File:", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=5)
        self.file_entry_var = tk.StringVar(value="Select an input video file...")
        file_entry = tk.Entry(left_panel, textvariable=self.file_entry_var, bg="#2D2D2D", fg=self.text_color, insertbackground=self.text_color, relief="flat", font=("Segoe UI", 9), state="readonly")
        file_entry.grid(row=1, column=1, sticky="ew", padx=(10, 5), pady=5)
        
        browse_file_btn = ttk.Button(left_panel, text="Browse...", command=self.select_video_file)
        browse_file_btn.grid(row=1, column=2, sticky="e", pady=5)
        
        # Output directory selector
        ttk.Label(left_panel, text="Output Folder:", style="Card.TLabel").grid(row=2, column=0, sticky="w", pady=5)
        self.folder_entry_var = tk.StringVar(value=self.output_directory)
        folder_entry = tk.Entry(left_panel, textvariable=self.folder_entry_var, bg="#2D2D2D", fg=self.text_color, insertbackground=self.text_color, relief="flat", font=("Segoe UI", 9), state="readonly")
        folder_entry.grid(row=2, column=1, sticky="ew", padx=(10, 5), pady=5)
        
        browse_folder_btn = ttk.Button(left_panel, text="Select...", command=self.select_output_folder)
        browse_folder_btn.grid(row=2, column=2, sticky="e", pady=5)
        
        # Separator
        ttk.Separator(left_panel, orient="horizontal").grid(row=3, column=0, columnspan=3, sticky="ew", pady=15)
        
        # 2. Rendering & Platform Presets Section
        ttk.Label(left_panel, text="2. Rendering Presets", style="Section.TLabel").grid(row=4, column=0, columnspan=3, sticky="w", pady=(0, 10))
        
        # Platform dimensions preset
        ttk.Label(left_panel, text="Layout Preset:", style="Card.TLabel").grid(row=5, column=0, sticky="w", pady=5)
        self.preset_combo_var = tk.StringVar(value="9:16 Vertical")
        preset_options = list(config.DIMENSION_PRESETS.keys())
        preset_combo = ttk.Combobox(left_panel, textvariable=self.preset_combo_var, values=preset_options, state="readonly")
        preset_combo.grid(row=5, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=5)
        preset_combo.bind("<<ComboboxSelected>>", self.on_layout_changed)
        
        # Subtitle Styles Preset
        ttk.Label(left_panel, text="Subtitle Style:", style="Card.TLabel").grid(row=6, column=0, sticky="w", pady=5)
        self.sub_combo_var = tk.StringVar(value="Viral Yellow 🔥")
        sub_options = ["Viral Yellow 🔥", "Viral Green ⚡", "Classic White 🎬", "Minimalist Dark 📱", "No Subtitles ❌"]
        sub_combo = ttk.Combobox(left_panel, textvariable=self.sub_combo_var, values=sub_options, state="readonly")
        sub_combo.grid(row=6, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=5)
        
        # Blur toggle (enabled only if letterboxing is possible)
        self.blur_check_var = tk.BooleanVar(value=config.BLUR_BACKGROUND)
        self.blur_chk = ttk.Checkbutton(left_panel, text="Add Blur background for Letterbox margins", variable=self.blur_check_var)
        self.blur_chk.grid(row=7, column=1, columnspan=2, sticky="w", padx=(10, 0), pady=10)
        
        # Separator
        ttk.Separator(left_panel, orient="horizontal").grid(row=8, column=0, columnspan=3, sticky="ew", pady=15)
        
        # 3. Fine Tuning Parameters Section
        ttk.Label(left_panel, text="3. Fine-Tuning Constraints", style="Section.TLabel").grid(row=9, column=0, columnspan=3, sticky="w", pady=(0, 10))
        
        # Max clips generated
        ttk.Label(left_panel, text="Max Clips:", style="Card.TLabel").grid(row=10, column=0, sticky="w", pady=5)
        self.clips_scale_var = tk.IntVar(value=config.MAX_CLIPS_TO_GENERATE)
        self.clips_scale_lbl = ttk.Label(left_panel, text="5 clips", style="Card.TLabel", foreground=self.accent_color)
        self.clips_scale_lbl.grid(row=10, column=2, sticky="e", pady=5)
        clips_scale = ttk.Scale(left_panel, from_=1, to=10, variable=self.clips_scale_var, command=lambda v: self.clips_scale_lbl.config(text=f"{int(float(v))} clips"))
        clips_scale.grid(row=10, column=1, sticky="ew", padx=(10, 10), pady=5)
        
        # Focal point crop slider
        ttk.Label(left_panel, text="Focal Point:", style="Card.TLabel").grid(row=11, column=0, sticky="w", pady=5)
        self.focal_scale_var = tk.DoubleVar(value=0.5)
        self.focal_scale_lbl = ttk.Label(left_panel, text="0.5 (Center)", style="Card.TLabel", foreground=self.sub_text_color)
        self.focal_scale_lbl.grid(row=11, column=2, sticky="e", pady=5)
        focal_scale = ttk.Scale(left_panel, from_=0.0, to=1.0, variable=self.focal_scale_var, command=lambda v: self.focal_scale_lbl.config(text=f"{float(v):.2f}"))
        focal_scale.grid(row=11, column=1, sticky="ew", padx=(10, 10), pady=5)
        
        # Clip Duration sliders (min / max)
        ttk.Label(left_panel, text="Clip Length:", style="Card.TLabel").grid(row=12, column=0, sticky="w", pady=5)
        
        durations_frame = ttk.Frame(left_panel, style="Card.TFrame")
        durations_frame.grid(row=12, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(durations_frame, text="Min:", style="Card.TLabel").pack(side="left", padx=(0, 5))
        self.min_dur_entry = tk.Entry(durations_frame, width=5, bg="#2D2D2D", fg=self.text_color, insertbackground=self.text_color, relief="flat", justify="center")
        self.min_dur_entry.insert(0, str(config.MIN_CLIP_DURATION))
        self.min_dur_entry.pack(side="left")
        
        ttk.Label(durations_frame, text="s  |  Max:", style="Card.TLabel").pack(side="left", padx=5)
        self.max_dur_entry = tk.Entry(durations_frame, width=5, bg="#2D2D2D", fg=self.text_color, insertbackground=self.text_color, relief="flat", justify="center")
        self.max_dur_entry.insert(0, str(config.MAX_CLIP_DURATION))
        self.max_dur_entry.pack(side="left")
        ttk.Label(durations_frame, text="s", style="Card.TLabel").pack(side="left", padx=2)
        
        # Whisper model size selector
        ttk.Label(left_panel, text="Whisper Model:", style="Card.TLabel").grid(row=13, column=0, sticky="w", pady=10)
        self.model_combo_var = tk.StringVar(value=config.WHISPER_MODEL)
        model_combo = ttk.Combobox(left_panel, textvariable=self.model_combo_var, values=["tiny", "base", "small", "medium", "large"], state="readonly")
        model_combo.grid(row=13, column=1, columnspan=2, sticky="ew", padx=(10, 0), pady=10)
        
        # Configure columns scaling for Left Panel
        left_panel.columnconfigure(1, weight=1)
        
        # --- RIGHT PANEL: Real-time Terminal Log Console ---
        right_panel = ttk.Frame(main_container)
        right_panel.pack(side="right", fill="both", expand=True)
        
        ttk.Label(right_panel, text="Execution Logs & Console Output", style="Section.TLabel", foreground=self.text_color).pack(anchor="w", pady=(0, 10))
        
        # Log Text Widget styled like a modern CLI console
        self.console_text = tk.Text(right_panel, bg="#1E1E1E", fg="#A9B7C6", insertbackground="#A9B7C6", highlightthickness=1, highlightbackground="#333333", selectbackground="#3F4244", wrap="word", font=("Consolas", 10))
        self.console_text.pack(fill="both", expand=True)
        
        # Scrollbar for console
        scrollbar = ttk.Scrollbar(self.console_text, command=self.console_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.console_text.config(yscrollcommand=scrollbar.set)
        self.console_text.configure(state="disabled")
        
        # Bottom controls and progress
        controls_frame = ttk.Frame(self.root, padding=(15, 10, 15, 15))
        controls_frame.pack(fill="x", side="bottom")
        
        # Process indicators
        self.progress_bar = ttk.Progressbar(controls_frame, mode="determinate")
        self.progress_bar.pack(fill="x", pady=(0, 10))
        
        self.status_lbl = ttk.Label(controls_frame, text="Ready.", font=("Segoe UI Italic", 10), foreground=self.sub_text_color)
        self.status_lbl.pack(side="left")
        
        # Action button
        self.action_btn = ttk.Button(controls_frame, text="GENERATE CLIPS 🚀", style="Action.TButton", command=self.start_processing)
        self.action_btn.pack(side="right")

    def select_video_file(self):
        """Displays visual video file selector."""
        file_path = filedialog.askopenfilename(
            title="Select Source Video File",
            filetypes=[("Video Files", "*.mp4 *.mov *.mkv"), ("All Files", "*.*")]
        )
        if file_path:
            self.input_video_path = os.path.abspath(file_path)
            self.file_entry_var.set(os.path.basename(self.input_video_path))
            # Auto populate output folder defaults to the same parent if empty
            if self.folder_entry_var.get() == config.OUTPUT_DIR and not os.path.exists(config.OUTPUT_DIR):
                parent_dir = os.path.dirname(self.input_video_path)
                out_folder = os.path.join(parent_dir, "shorts_output")
                self.output_directory = out_folder
                self.folder_entry_var.set(out_folder)

    def select_output_folder(self):
        """Displays designated output folder selector."""
        folder = filedialog.askdirectory(title="Designate Output Folder")
        if folder:
            self.output_directory = os.path.abspath(folder)
            self.folder_entry_var.set(self.output_directory)

    def on_layout_changed(self, event):
        """Event triggered when a user changes layout presets (Vertical/Landscape/Square)."""
        selected_layout = self.preset_combo_var.get()
        preset = config.DIMENSION_PRESETS.get(selected_layout)
        if preset:
            # Enable/disable blur check button based on preset
            if selected_layout == "16:9 Landscape":
                self.blur_check_var.set(False)
                self.blur_chk.state(["disabled"])
            else:
                self.blur_check_var.set(preset["blur_background"])
                self.blur_chk.state(["!disabled"])

    def poll_logs(self):
        """Reads log queue from standard outputs and prints them safely to text widget."""
        try:
            while True:
                msg = self.log_queue.queue.get_nowait()
                self.console_text.configure(state="normal")
                self.console_text.insert(tk.END, msg)
                self.console_text.see(tk.END)
                self.console_text.configure(state="disabled")
        except queue.Empty:
            pass
        
        # Keep checking every 100 milliseconds
        self.root.after(100, self.poll_logs)

    def show_ffmpeg_missing_warning(self):
        """Pops up a detailed setup dialogue instruction warning if FFmpeg is missing from PATH."""
        messagebox.showerror(
            "System Dependency Missing",
            "YouTube Shorts Maker requires FFmpeg and FFprobe to perform audio scanning, video trimming, dynamic layout reframing, and subtitle burning.\n\n"
            "We could not find FFmpeg in your system environment PATH, so the 'Generate Clips' button has been disabled.\n\n"
            "How to install quickly on Windows:\n"
            "1. Close this GUI window.\n"
            "2. Open PowerShell as Administrator (Right click PowerShell -> Run as Administrator).\n"
            "3. Execute the following installation command:\n"
            "   winget install Gyan.FFmpeg\n\n"
            "4. Once the installation completes, close your terminal and run '.\\run.bat' again to reload the system PATH environment."
        )

    def start_processing(self):
        """Begins background thread execution for video processing."""
        if self.is_processing:
            return
            
        # 1. Validation
        if not self.input_video_path or not os.path.exists(self.input_video_path):
            messagebox.showerror("Selection Error", "Please select a valid input video file first!")
            return
            
        try:
            min_dur = int(self.min_dur_entry.get())
            max_dur = int(self.max_dur_entry.get())
            if min_dur >= max_dur or min_dur < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Value Error", "Duration values must be positive integers, and Min must be less than Max!")
            return
            
        # 2. Lock UI controls
        self.is_processing = True
        self.action_btn.state(["disabled"])
        self.status_lbl.configure(text="Initializing pipeline...", foreground=self.accent_color)
        self.progress_bar.config(mode="indeterminate")
        self.progress_bar.start(10)
        
        # Clear Console Log Screen
        self.console_text.configure(state="normal")
        self.console_text.delete("1.0", tk.END)
        self.console_text.configure(state="disabled")
        
        # 3. Apply settings back to dynamic config
        # Layout / Resolution Preset
        layout_name = self.preset_combo_var.get()
        layout_details = config.DIMENSION_PRESETS[layout_name]
        config.OUTPUT_RESOLUTION = layout_details["resolution"]
        config.BLUR_BACKGROUND = self.blur_check_var.get()
        config.DIMENSION_PRESET = layout_name
        
        # Subtitle Styles mapping
        sub_style_map = {
            "Viral Yellow 🔥": "viral_yellow",
            "Viral Green ⚡": "viral_cyan",
            "Classic White 🎬": "classic_white",
            "Minimalist Dark 📱": "minimal_dark",
            "No Subtitles ❌": "none"
        }
        selected_sub = self.sub_combo_var.get()
        config.SUBTITLE_STYLE_PRESET = sub_style_map[selected_sub]
        
        # Tuning variables
        config.MAX_CLIPS_TO_GENERATE = self.clips_scale_var.get()
        config.MIN_CLIP_DURATION = min_dur
        config.MAX_CLIP_DURATION = max_dur
        config.WHISPER_MODEL = self.model_combo_var.get()
        config.OUTPUT_DIR = self.output_directory
        
        # Redirect standard output / stderr to queue
        sys.stdout = self.log_queue
        sys.stderr = self.log_queue
        
        # 4. Spawn rendering thread
        thread = threading.Thread(target=self.run_pipeline_thread, args=(layout_name, selected_sub))
        thread.daemon = True
        thread.start()

    def run_pipeline_thread(self, layout_name, sub_name):
        """Runs inside background thread, executing our optimized video pipeline."""
        start_time = time.time()
        error_occurred = False
        rendered_clips = []
        
        try:
            print("=" * 60)
            print("         GUI PIPELINE STARTING")
            print("=" * 60)
            print(f" Source Video: {self.input_video_path}")
            print(f" Designated Out: {config.OUTPUT_DIR}")
            print(f" Aspect Preset:  {layout_name} ({config.OUTPUT_RESOLUTION[0]}x{config.OUTPUT_RESOLUTION[1]})")
            print(f" Caption Style:  {sub_name}")
            print(f" Whisper Model:  {config.WHISPER_MODEL}")
            print(f" Constraints:    {config.MIN_CLIP_DURATION}s to {config.MAX_CLIP_DURATION}s (Max {config.MAX_CLIPS_TO_GENERATE} clips)")
            print("=" * 60 + "\n")
            
            # A. Initialize Folders
            config.initialize_directories()
            
            # B. Analyze video for pauses/speech energy
            segments = analyser.find_best_segments(self.input_video_path, max_clips=config.MAX_CLIPS_TO_GENERATE)
            
            if not segments:
                print("[Error] No candidate segments found inside the audio analysis.")
                error_occurred = True
            else:
                # C. Process each segment
                for idx, seg in enumerate(segments):
                    clip_num = idx + 1
                    print(f"\n--- Slicing and rendering Short #{clip_num:02d} of {len(segments)} ---")
                    
                    temp_trimmed_path = os.path.join(config.TEMP_DIR, f"temp_trim_{clip_num:02d}.mp4")
                    temp_sub_path = os.path.join(config.TEMP_DIR, f"temp_subs_{clip_num:02d}.ass")
                    final_output_path = os.path.join(config.OUTPUT_DIR, f"shorts_clip_{clip_num:02d}.mp4")
                    
                    # 1. Trim Precise High-Quality segment
                    self.status_lbl.configure(text=f"Trimming clip #{clip_num}...")
                    success = clipper.trim_segment(
                        input_path=self.input_video_path,
                        output_path=temp_trimmed_path,
                        start_time=seg["start"],
                        end_time=seg["end"]
                    )
                    
                    if not success:
                        print(f"[Warning] Slicing failed for segment #{clip_num}. Skipping.")
                        continue
                        
                    # 2. Whisper transcription and sub style formatting
                    self.status_lbl.configure(text=f"Captioning clip #{clip_num}...")
                    subs_exist = captioner.generate_subtitles(
                        video_clip_path=temp_trimmed_path,
                        output_ass_path=temp_sub_path,
                        model_name=config.WHISPER_MODEL,
                        preset_name=config.SUBTITLE_STYLE_PRESET
                    )
                    
                    sub_path_for_renderer = temp_sub_path if subs_exist else None
                    
                    # 3. Dynamic Crop/Blur Visual Framer overlay & Export
                    self.status_lbl.configure(text=f"Rendering vertical output #{clip_num}...")
                    render_success = exporter.render_short(
                        trimmed_clip_path=temp_trimmed_path,
                        output_path=final_output_path,
                        blur_bg=config.BLUR_BACKGROUND,
                        focal_point=self.focal_scale_var.get(),
                        subtitle_path=sub_path_for_renderer
                    )
                    
                    if render_success:
                        clip_dur = seg["end"] - seg["start"]
                        rendered_clips.append({
                            "filename": os.path.basename(final_output_path),
                            "duration": f"{clip_dur:.2f}s",
                            "range": f"{seg['start']:.2f}s - {seg['end']:.2f}s"
                        })
                        print(f"[Success] Saved: '{os.path.basename(final_output_path)}' ({clip_dur:.2f}s)")
                    else:
                        print(f"[Error] Visual rendering crashed for segment #{clip_num}.")
                        
            # D. Temporary folder cleanup
            print("\n[Cleanup] Cleaning up temporary working cache files...")
            if os.path.exists(config.TEMP_DIR):
                for f in os.listdir(config.TEMP_DIR):
                    f_path = os.path.join(config.TEMP_DIR, f)
                    try:
                        if os.path.isfile(f_path):
                            os.remove(f_path)
                    except:
                        pass
                        
            # E. Summary print
            total_dur = time.time() - start_time
            print("\n" + "=" * 60)
            print("                 EXPORT SUMMARY COMPLETED")
            print("=" * 60)
            print(f"Total processing time: {total_dur:.2f} seconds")
            print(f"Successfully Rendered: {len(rendered_clips)} clips")
            print("-" * 60)
            for rc in rendered_clips:
                print(f"  • {rc['filename']} ({rc['duration']}, segment {rc['range']})")
            print("\nFiles are located in:")
            print(f" -> {config.OUTPUT_DIR}")
            print("=" * 60 + "\n")
            
        except Exception as e:
            print(f"\n[CRITICAL ERROR] Pipeline crashed completely: {e}")
            error_occurred = True
            
        finally:
            # Restore standard output streams
            sys.stdout = self.original_stdout
            sys.stderr = self.original_stderr
            
            # Post pipeline actions back on the main thread
            self.root.after(0, lambda: self.on_pipeline_finished(error_occurred, len(rendered_clips)))

    def on_pipeline_finished(self, error_occurred, clips_count):
        """Triggered once background rendering thread completes."""
        self.is_processing = False
        self.progress_bar.stop()
        self.progress_bar.config(mode="determinate", value=100)
        
        # Unlock UI button
        self.action_btn.state(["!disabled"])
        
        if error_occurred:
            self.status_lbl.configure(text="Processing crashed with errors.", foreground="red")
            messagebox.showerror("Pipeline Failed", "Shorts generation encountered a critical error. See the console logs for details.")
        elif clips_count == 0:
            self.status_lbl.configure(text="No files exported.", foreground="yellow")
            messagebox.showwarning("Warning", "No clips could be successfully exported. Review the log output.")
        else:
            self.status_lbl.configure(text=f"Process finished. Generated {clips_count} clips successfully!", foreground=self.success_color)
            messagebox.showinfo("Export Success!", f"Successfully analyzed, sliced, and rendered {clips_count} vertical clips to your output folder!\n\nLocation: {config.OUTPUT_DIR}")

def launch_gui():
    """Initializes and runs the main Tkinter Desktop window loop."""
    root = tk.Tk()
    app = YouTubeShortsMakerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    launch_gui()
