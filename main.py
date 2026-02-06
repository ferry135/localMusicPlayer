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
        self.title("本地音乐播放器")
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
        
        # Restore State
        self.restore_state()
        
        # Bind Close Event
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_widgets(self):
        # Main Layout
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill=BOTH, expand=YES)
        
        # Top: Control Bar (Add Files)
        top_bar = ttk.Frame(main_frame)
        top_bar.pack(fill=X, pady=5)
        
        ttk.Button(top_bar, text="添加文件夹", command=self.add_folder, bootstyle="primary").pack(side=LEFT, padx=5)
        ttk.Button(top_bar, text="清空列表", command=self.clear_playlist, bootstyle="secondary").pack(side=LEFT, padx=5)
        
        # Search & Filter Area
        search_frame = ttk.Frame(top_bar)
        search_frame.pack(side=RIGHT, padx=5)
        
        self.search_var = tk.StringVar()
        self.search_var.trace("w", self.on_search_change)
        ttk.Entry(search_frame, textvariable=self.search_var, width=20).pack(side=LEFT, padx=5)
        ttk.Label(search_frame, text="搜索:").pack(side=LEFT)
        
        self.filter_no_lyrics_var = tk.BooleanVar()
        ttk.Checkbutton(search_frame, text="仅无内嵌歌词", variable=self.filter_no_lyrics_var, command=self.refresh_playlist_view, bootstyle="round-toggle").pack(side=LEFT, padx=10)
        
        ttk.Button(search_frame, text="定位当前", command=self.locate_current_song, bootstyle="info-outline").pack(side=LEFT, padx=5)
        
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
        
        self.mode_btn = ttk.Button(center_btn, text="顺序", command=self.toggle_mode, bootstyle="info-outline", width=6)
        self.mode_btn.pack(side=LEFT, padx=10)

        ttk.Button(center_btn, text="上一首", command=self.prev_song, bootstyle="link").pack(side=LEFT, padx=10)
        self.play_btn = ttk.Button(center_btn, text="播放", command=self.toggle_play, bootstyle="success-outline", width=10)
        self.play_btn.pack(side=LEFT, padx=10)
        ttk.Button(center_btn, text="下一首", command=self.next_song, bootstyle="link").pack(side=LEFT, padx=10)
        
        # Volume
        vol_frame = ttk.Frame(btn_frame)
        vol_frame.pack(side=RIGHT)
        ttk.Label(vol_frame, text="音量").pack(side=LEFT)
        self.vol_scale = ttk.Scale(vol_frame, from_=0, to=1, value=0.5, length=100, command=self.on_volume_change)
        self.vol_scale.pack(side=LEFT, padx=5)

        # Center: Split View (Playlist | Lyrics)
        paned = ttk.Panedwindow(main_frame, orient=HORIZONTAL)
        paned.pack(fill=BOTH, expand=YES, pady=10)
        
        # Left: Playlist
        playlist_frame = ttk.Labelframe(paned, text="播放列表", padding=5)
        paned.add(playlist_frame, weight=1)
        
        columns = ("title", "artist", "duration", "embedded_lyrics")
        self.tree = ttk.Treeview(playlist_frame, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("title", text="标题")
        self.tree.heading("artist", text="歌手")
        self.tree.heading("duration", text="时长")
        self.tree.heading("embedded_lyrics", text="内嵌歌词")
        self.tree.column("title", width=200)
        self.tree.column("artist", width=100)
        self.tree.column("duration", width=60, anchor=CENTER)
        self.tree.column("embedded_lyrics", width=60, anchor=CENTER)
        
        # Scrollbar for playlist
        scrollbar = ttk.Scrollbar(playlist_frame, orient=VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        
        self.tree.pack(side=LEFT, fill=BOTH, expand=YES)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Right: Lyrics
        lyrics_frame = ttk.Labelframe(paned, text="歌词", padding=10)
        paned.add(lyrics_frame, weight=2)
        
        # Current Song Info
        self.info_label = ttk.Label(lyrics_frame, text="暂无播放", font=("Helvetica", 16, "bold"), anchor="center")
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

    def on_search_change(self, *args):
        self.refresh_playlist_view()

    def refresh_playlist_view(self):
        # Clear current view
        self.tree.delete(*self.tree.get_children())
        
        search_text = self.search_var.get().lower()
        filter_no_lyrics = self.filter_no_lyrics_var.get()
        
        for item in self.playlist:
            # Filter Logic
            if filter_no_lyrics and item.get("has_embedded_lyrics", False):
                continue
                
            if search_text:
                # Search in title or artist
                title = item.get("title", "").lower()
                artist = item.get("artist", "").lower()
                if search_text not in title and search_text not in artist:
                    continue
            
            # Add to treeview
            dur_str = self.format_time(item["duration"])
            lyrics_status = "有" if item.get("has_embedded_lyrics") else "无"
            
            # We need to track the original index or handle playback mapping differently if we filter.
            # Current implementation uses index directly from playlist list.
            # But treeview is now filtered.
            # So double click on treeview needs to find the real index in self.playlist.
            # We can store the real index in the item tags or values (hidden) or lookup by path.
            # Let's add path as a hidden value or just lookup.
            # Treeview values: (title, artist, duration, embedded_lyrics, path) -> path is hidden column?
            # Or just lookup by path since path is unique enough.
            
            # Let's add path to values but not show it in columns.
            # Treeview columns defined are: title, artist, duration, embedded_lyrics
            # We can insert more values than columns, they just won't be shown if column not defined?
            # No, standard tkinter treeview shows extra values? No.
            # Best way: Use iid as index or path.
            # Let's use playlist index as iid.
            
            # Find original index
            original_index = self.playlist.index(item)
            self.tree.insert("", END, iid=str(original_index), values=(item["title"], item["artist"], dur_str, lyrics_status))

    def locate_current_song(self):
        if self.current_index != -1:
            iid = str(self.current_index)
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.see(iid)
            else:
                # It might be hidden by filter
                messagebox.showinfo("提示", "当前歌曲在过滤视图中不可见。")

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
            config = {
                "folders": self.library_folders,
                "play_mode": self.play_mode,
                "volume": self.player.volume
            }
            
            # Save current playback state
            if self.current_index != -1 and self.current_index < len(self.playlist):
                config["last_played_path"] = self.playlist[self.current_index]["path"]
                config["last_progress"] = self.player.get_current_time()
            
            with open("config.json", "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")
            
    def restore_state(self):
        try:
            if os.path.exists("config.json"):
                with open("config.json", "r", encoding="utf-8") as f:
                    config = json.load(f)
                    
                # Restore Play Mode
                mode = config.get("play_mode", "sequence")
                if mode == "shuffle":
                    self.toggle_mode()
                
                # Restore Volume
                vol = config.get("volume", 0.5)
                self.vol_scale.set(vol)
                self.player.set_volume(vol)
                
                # Restore Last Played Song
                last_path = config.get("last_played_path")
                last_progress = config.get("last_progress", 0)
                
                if last_path:
                    # Find index
                    for i, item in enumerate(self.playlist):
                        if item["path"] == last_path:
                            self.play_index(i)
                            # Pause immediately to not startle user? 
                            # User asked "restore to song", usually implies ready to play or paused.
                            # Let's keep it paused by default or seek and pause.
                            # play_index() starts playing. We should pause and seek.
                            self.player.pause()
                            self.update_play_btn_text("播放")
                            self.player.seek(last_progress)
                            # Update slider manually since timer might overwrite or lag
                            self.progress_var.set(last_progress)
                            self.time_label.config(text=f"{self.format_time(last_progress)} / {self.format_time(self.duration)}")
                            break
                            
        except Exception as e:
            print(f"Error restoring state: {e}")

    def on_close(self):
        self.save_config()
        self.destroy()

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
                messagebox.showinfo("提示", "未找到音频文件。")
            return
            
        # Process metadata
        new_items = []
        for f in files:
            # Check if file path is already in playlist to avoid exact duplicates
            if any(p['path'] == f for p in self.playlist):
                continue
                
            meta = extract_metadata(f)
            meta["path"] = f
            self.playlist.append(meta)
            new_items.append(meta)

        if save:
            if folder not in self.library_folders:
                self.library_folders.append(folder)
                self.save_config()
        
        # Refresh view to show new items (and respect filters)
        self.refresh_playlist_view()

    def format_time(self, seconds):
        if not seconds: return "00:00"
        m = int(seconds // 60)
        s = int(seconds % 60)
        return f"{m:02}:{s:02}"

    def on_double_click(self, event):
        item = self.tree.selection()
        if item:
            # We used iid as the original index in playlist
            index_str = item[0] 
            try:
                index = int(index_str)
                self.play_index(index)
            except ValueError:
                pass

    def play_index(self, index):
        if 0 <= index < len(self.playlist):
            self.current_index = index
            meta = self.playlist[index]
            
            # Load and Play
            if self.player.load(meta["path"]):
                self.player.play()
                self.update_play_btn_text("暂停")
                self.info_label.config(text=f"{meta['title']} - {meta['artist']}")
                self.duration = meta["duration"]
                self.progress_scale.configure(to=self.duration)
                
                # Reset Lyrics
                self.current_lyrics = meta["lyrics"]
                self.last_highlight_index = -1
                self.display_lyrics()
            else:
                messagebox.showerror("错误", "播放文件失败。")

    def display_lyrics(self):
        self.lyrics_text.config(state="normal")
        self.lyrics_text.delete("1.0", END)
        
        if not self.current_lyrics:
            self.lyrics_text.insert(END, "\n\n\n暂无歌词。", "center")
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
            self.update_play_btn_text("暂停")
        elif self.player.is_busy():
            self.player.pause()
            self.update_play_btn_text("播放")
        else:
            # Stopped or initial
            if self.current_index != -1:
                self.play_index(self.current_index)

    def update_play_btn_text(self, text):
        self.play_btn.config(text=text)

    def toggle_mode(self):
        if self.play_mode == "sequence":
            self.play_mode = "shuffle"
            self.mode_btn.config(text="随机")
        else:
            self.play_mode = "sequence"
            self.mode_btn.config(text="顺序")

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
        self.info_label.config(text="暂无播放")
        
        # Clear Saved Folders
        self.library_folders = []
        self.save_config()

if __name__ == "__main__":
    app = App()
    app.mainloop()
