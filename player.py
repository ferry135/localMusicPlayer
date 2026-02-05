import pygame

class MusicPlayer:
    def __init__(self):
        pygame.mixer.init()
        self.current_file = None
        self.paused = False
        self.start_offset = 0.0 # Time offset in seconds where we started playing
        self.volume = 0.5
        
    def load(self, file_path):
        self.current_file = file_path
        self.start_offset = 0.0
        self.paused = False
        try:
            pygame.mixer.music.load(file_path)
            return True
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            return False

    def play(self):
        """Resumes or starts playing from 0."""
        if self.paused:
            pygame.mixer.music.unpause()
            self.paused = False
        else:
            self.start_playback(0.0)

    def start_playback(self, start_time):
        """Starts playback from a specific time (seconds)."""
        try:
            pygame.mixer.music.play(start=start_time)
            self.start_offset = start_time
            self.paused = False
        except Exception as e:
            print(f"Error starting playback: {e}")

    def pause(self):
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.pause()
            self.paused = True
            
    def unpause(self):
        if self.paused:
            pygame.mixer.music.unpause()
            self.paused = False

    def stop(self):
        pygame.mixer.music.stop()
        self.paused = False
        self.start_offset = 0.0
        
    def set_volume(self, volume):
        """volume: 0.0 to 1.0"""
        self.volume = volume
        pygame.mixer.music.set_volume(volume)
        
    def get_current_time(self):
        """Returns current position in seconds."""
        # pygame.mixer.music.get_pos() returns milliseconds since play() was called
        # It returns -1 if not playing
        
        if not pygame.mixer.music.get_busy() and not self.paused:
            return 0.0
            
        current_ms = pygame.mixer.music.get_pos()
        
        if current_ms == -1:
            return self.start_offset # Approximation
            
        return self.start_offset + (current_ms / 1000.0)
        
    def seek(self, time_seconds):
        """Seeks to a specific time in seconds."""
        # To seek, we must restart playback from that position
        self.start_playback(time_seconds)

    def is_busy(self):
        return pygame.mixer.music.get_busy()
