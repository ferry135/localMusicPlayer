import os
import random
import json
import tkinter as tk
from tkinter import filedialog, messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from player import MusicPlayer
from utils import extract_metadata

class App(ttk.Window):
    def __init__(self):
        super().__init__(themename="darkly")
        self.title("Local Music Player")
        self.geometry("900x600")
        
        self.player = MusicPlayer()
        self.playlist = [] # List of metadata dicts
        self.current_index = -1
        self.play_mode = "sequence" # sequence, shuffle
        self.current_lyrics = [] 
        self.dragging_slider = False
        self.duration = 0
        self.last_highlight_index = -1
        
        # UI Setup
        self.create_widgets()
        
        # Load Config and Files
        self.load_config()
        
        # Start update loop
        self.update_timer()

    def create_widgets(self):
        # Main Layout
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill=BOTH, expand=YES)
        
        # Top: Control Bar (Add Files)
        top_bar = ttk.Frame(main_frame)
        top_bar.pack(fill=X, pady=5)
        
        ttk.Button(top_bar, text="Add Folder", command=self.add_folder, bootstyle="primary").pack(side=LEFT, padx=5)
        ttk.Button(top_bar, text="Clear List", command=self.clear_playlist, bootstyle="secondary").pack(side=LEFT, padx=5)
        
        # Bottom: Player Controls
        control_frame = ttk.Frame(main_frame, padding=10)
        control_frame.pack(fill=X, side=BOTTOM)
        
        # Progress Bar / Slider
        self.time_label = ttk.Label(control_frame, text="00:00 / 00:00", width=15)
        self.time_label.pack(side=TOP, anchor=E)
        
        self.progress_var = tk.DoubleVar()
        self.progress_scale = ttk.Scale(control_frame, variable=self.progress_var, from_=0, to=100, command=self.on_seek_start)
        self.progress_scale.pack(fill=X, pady=5)
        # Bind release to perform seek
        self.progress_scale.bind("<ButtonRelease-1>", self.on_seek_end)
        
        # Buttons
        btn_frame = ttk.Frame(control_frame)
        btn_frame.pack(fill=X, pady=5)
        
        # Center buttons
        center_btn = ttk.Frame(btn_frame)
        center_btn.pack(side=TOP, anchor=CENTER)
        
        self.mode_btn = ttk.Button(center_btn, text="Seq", command=self.toggle_mode, bootstyle="info-outline", width=6)
        self.mode_btn.pack(side=LEFT, padx=10)

        ttk.Button(center_btn, text="Prev", command=self.prev_song, bootstyle="link").pack(side=LEFT, padx=10)
        self.play_btn = ttk.Button(center_btn, text="Play", command=self.toggle_play, bootstyle="success-outline", width=10)
        self.play_btn.pack(side=LEFT, padx=10)
        ttk.Button(center_btn, text="Next", command=self.next_song, bootstyle="link").pack(side=LEFT, padx=10)
        
        # Volume
        vol_frame = ttk.Frame(btn_frame)
        vol_frame.pack(side=RIGHT)
        ttk.Label(vol_frame, text="Vol").pack(side=LEFT)
        self.vol_scale = ttk.Scale(vol_frame, from_=0, to=1, value=0.5, length=100, command=self.on_volume_change)
        self.vol_scale.pack(side=LEFT, padx=5)

        # Center: Split View (Playlist | Lyrics)
        paned = ttk.Panedwindow(main_frame, orient=HORIZONTAL)
        paned.pack(fill=BOTH, expand=YES, pady=10)
        
        # Left: Playlist
        playlist_frame = ttk.Labelframe(paned, text="Playlist", padding=5)
        paned.add(playlist_frame, weight=1)
        
        columns = ("title", "artist", "duration")
        self.tree = ttk.Treeview(playlist_frame, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("title", text="Title")
        self.tree.heading("artist", text="Artist")
        self.tree.heading("duration", text="Duration")
        self.tree.column("title", width=200)
        self.tree.column("artist", width=100)
        self.tree.column("duration", width=60, anchor=CENTER)
        
        # Scrollbar for playlist
        scrollbar = ttk.Scrollbar(playlist_frame, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side=LEFT, fill=BOTH, expand=YES)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Right: Lyrics
        lyrics_frame = ttk.Labelframe(paned, text="Lyrics", padding=10)
        paned.add(lyrics_frame, weight=2)
        
        # Current Song Info
        self.info_label = ttk.Label(lyrics_frame, text="No Song Playing", font=("Helvetica", 16, "bold"), anchor="center")
        self.info_label.pack(fill=X, pady=(0, 10))
        
        # Lyrics Text
        self.lyrics_text = tk.Text(lyrics_frame, font=("Segoe UI", 12), state="disabled", bg="#222", fg="#888", wrap="word", padx=20, pady=20, borderwidth=0, selectbackground="#222")
        self.lyrics_text.pack(fill=BOTH, expand=YES)
        self.lyrics_text.tag_configure("center", justify='center')
        self.lyrics_text.tag_configure("highlight", foreground="#fff", font=("Segoe UI", 16, "bold"))
        
        # Bottom: Player Controls - Moved to top of this function to ensure correct packing order
        # control_frame = ttk.Frame(main_frame, padding=10)
        # control_frame.pack(fill=X, side=BOTTOM)
        # ... (rest of control code was moved)

    def load_config(self):
        self.library_folders = []
        try:
            if os.path.exists("config.json"):
                with open("config.json", "r", encoding="utf-8") as f:
                    config = json.load(f)
                    self.library_folders = config.get("folders", [])
                    
                # Auto-load saved folders
                for folder in self.library_folders:
                    if os.path.exists(folder):
                        self.scan_folder(folder, save=False)
        except Exception as e:
            print(f"Error loading config: {e}")

    def save_config(self):
        try:
            config = {"folders": self.library_folders}
            with open("config.json", "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")

    def add_folder(self):
        folder = filedialog.askdirectory()
        if not folder:
            return
        self.scan_folder(folder)

    def scan_folder(self, folder, save=True):
        # Check if already added to avoid duplicates if user re-adds
        # But we might want to rescan for new files. 
        # For now, we allow rescan.
        
        # Scan files
        audio_exts = ('.mp3', '.flac', '.ogg', '.wav')
        files = []
        for root, _, filenames in os.walk(folder):
            for f in filenames:
                if f.lower().endswith(audio_exts):
                    files.append(os.path.join(root, f))
        
        if not files:
            # Only show message if user manually added it
            if save:
                messagebox.showinfo("Info", "No audio files found.")
            return
            
        # Process metadata
        for f in files:
            # Check if file path is already in playlist to avoid exact duplicates
            if any(p['path'] == f for p in self.playlist):
                continue
                
            meta = extract_metadata(f)
            meta["path"] = f
            self.playlist.append(meta)
            # Add to treeview
            dur_str = self.format_time(meta["duration"])
            self.tree.insert("", END, values=(meta["title"], meta["artist"], dur_str))

        if save:
            if folder not in self.library_folders:
                self.library_folders.append(folder)
                self.save_config()

    def format_time(self, seconds):
        if not seconds: return "00:00"
        m = int(seconds // 60)
        s = int(seconds % 60)
        return f"{m:02}:{s:02}"

    def on_double_click(self, event):
        item = self.tree.selection()
        if item:
            index = self.tree.index(item[0])
            self.play_index(index)

    def play_index(self, index):
        if 0 <= index < len(self.playlist):
            self.current_index = index
            meta = self.playlist[index]
            
            # Load and Play
            if self.player.load(meta["path"]):
                self.player.play()
                self.update_play_btn_text("Pause")
                self.info_label.config(text=f"{meta['title']} - {meta['artist']}")
                self.duration = meta["duration"]
                self.progress_scale.configure(to=self.duration)
                
                # Reset Lyrics
                self.current_lyrics = meta["lyrics"]
                self.last_highlight_index = -1
                self.display_lyrics()
            else:
                messagebox.showerror("Error", "Failed to play file.")

    def display_lyrics(self):
        self.lyrics_text.config(state="normal")
        self.lyrics_text.delete("1.0", END)
        
        if not self.current_lyrics:
            self.lyrics_text.insert(END, "\n\n\nNo lyrics available.", "center")
        else:
            # Insert lyrics with line tracking
            # We pad top and bottom to make centering easier
            self.lyrics_text.insert(END, "\n" * 5, "center")
            for i, line in enumerate(self.current_lyrics):
                self.lyrics_text.insert(END, line["text"] + "\n", ("center", f"line_{i}"))
            self.lyrics_text.insert(END, "\n" * 5, "center")
                
        self.lyrics_text.config(state="disabled")

    def toggle_play(self):
        if self.current_index == -1 and self.playlist:
            self.play_index(0)
            return
        
        if not self.playlist:
            return

        if self.player.paused:
            self.player.unpause()
            self.update_play_btn_text("Pause")
        elif self.player.is_busy():
            self.player.pause()
            self.update_play_btn_text("Play")
        else:
            # Stopped or initial
            if self.current_index != -1:
                self.play_index(self.current_index)

    def update_play_btn_text(self, text):
        self.play_btn.config(text=text)

    def toggle_mode(self):
        if self.play_mode == "sequence":
            self.play_mode = "shuffle"
            self.mode_btn.config(text="Rand")
        else:
            self.play_mode = "sequence"
            self.mode_btn.config(text="Seq")

    def prev_song(self):
        if self.current_index > 0:
            self.play_index(self.current_index - 1)

    def next_song(self):
        if not self.playlist:
            return

        if self.play_mode == "shuffle" and len(self.playlist) > 1:
            # Pick random index distinct from current if possible
            new_index = self.current_index
            while new_index == self.current_index:
                new_index = random.randint(0, len(self.playlist) - 1)
            self.play_index(new_index)
        else:
            # Sequential (Loop)
            if self.current_index < len(self.playlist) - 1:
                self.play_index(self.current_index + 1)
            elif self.playlist: # Loop to start
                self.play_index(0)

    def on_volume_change(self, val):
        self.player.set_volume(float(val))

    def on_seek_start(self, val):
        self.dragging_slider = True

    def on_seek_end(self, event):
        val = self.progress_var.get()
        self.player.seek(val)
        self.dragging_slider = False

    def update_timer(self):
        if self.player.is_busy() and not self.player.paused:
            cur_time = self.player.get_current_time()
            
            # Update slider
            if not self.dragging_slider:
                self.progress_var.set(cur_time)
                
            # Update time label
            self.time_label.config(text=f"{self.format_time(cur_time)} / {self.format_time(self.duration)}")
            
            # Update lyrics
            self.sync_lyrics(cur_time)
            
        elif not self.player.paused and self.current_index != -1 and self.playlist:
            # Check if song finished naturally
            # Note: is_busy() is False when music stops.
            # We assume if it's not busy, not paused, and we have a current song, it finished.
            # But we must ensure it's not just "stopped" by user.
            # User stop calls player.stop() which sets paused=False.
            # However, user stop resets current_index to -1 in clear_playlist.
            # If we just hit Stop button (not implemented yet, only Pause), we might need a flag.
            # But here we only have Pause/Play. So if it's not busy and not paused, it's finished.
            self.next_song()
        
        self.after(100, self.update_timer)

    def sync_lyrics(self, cur_time):
        if not self.current_lyrics:
            return
            
        # Find current line
        active_index = -1
        for i, line in enumerate(self.current_lyrics):
            if line["time"] <= cur_time:
                active_index = i
            else:
                break
        
        if active_index != -1 and active_index != self.last_highlight_index:
            self.highlight_line(active_index)
            self.last_highlight_index = active_index

    def highlight_line(self, index):
        self.lyrics_text.config(state="normal")
        # Remove old highlights
        self.lyrics_text.tag_remove("highlight", "1.0", END)
        
        # Add highlight
        # Note: We added 5 newlines at start, so line index is index + 1 + 5
        # Text widget lines start at 1.
        line_num = index + 1 + 5
        
        line_start = f"{line_num}.0"
        line_end = f"{line_num}.end"
        
        self.lyrics_text.tag_add("highlight", line_start, line_end)
        self.lyrics_text.see(line_start)
        self.lyrics_text.config(state="disabled")

    def clear_playlist(self):
        self.player.stop()
        self.playlist = []
        self.tree.delete(*self.tree.get_children())
        self.current_index = -1
        self.current_lyrics = []
        self.display_lyrics()
        self.info_label.config(text="No Song Playing")
        
        # Clear Saved Folders
        self.library_folders = []
        self.save_config()

if __name__ == "__main__":
    app = App()
    app.mainloop()
