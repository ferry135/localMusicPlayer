import os
import re
import mutagen
from mutagen.id3 import ID3, USLT
from mutagen.flac import FLAC
from mutagen.mp3 import MP3

def parse_lrc(lrc_text):
    """
    Parses LRC text into a list of dictionaries (time, text).
    Format: [mm:ss.xx]lyrics
    """
    lyrics = []
    # Regex to match [mm:ss.xx] or [mm:ss.xxx]
    regex = r"\[(\d{2}):(\d{2})\.(\d{2,3})\](.*)"
    
    for line in lrc_text.splitlines():
        match = re.match(regex, line)
        if match:
            minutes = int(match.group(1))
            seconds = int(match.group(2))
            ms_str = match.group(3)
            milliseconds = int(ms_str)
            
            # Normalize milliseconds to seconds
            # If 2 digits, it's centiseconds (x/100). If 3, it's milliseconds (x/1000).
            if len(ms_str) == 2:
                total_seconds = minutes * 60 + seconds + milliseconds / 100.0
            else:
                total_seconds = minutes * 60 + seconds + milliseconds / 1000.0
            
            text = match.group(4).strip()
            # Only add if there is text, or keep empty lines if preferred for spacing?
            # Usually players skip empty lines or show them as blank. We'll keep them.
            lyrics.append({"time": total_seconds, "text": text})
            
    # Sort by time just in case
    lyrics.sort(key=lambda x: x["time"])
    return lyrics

def extract_metadata(file_path):
    """
    Extracts metadata and lyrics from an audio file.
    Returns a dict with title, artist, duration, lyrics (parsed).
    """
    metadata = {
        "title": os.path.basename(file_path),
        "artist": "Unknown Artist",
        "duration": 0,
        "lyrics": [],
        "has_embedded_lyrics": False
    }
    
    try:
        audio = mutagen.File(file_path)
        
        if audio:
            # Duration
            if hasattr(audio.info, 'length'):
                metadata["duration"] = audio.info.length
            
            # Tags (Title/Artist)
            tags = audio.tags
            if tags:
                # Handle ID3 (MP3)
                if hasattr(tags, 'getall'): 
                    # ID3 spec: TIT2 (Title), TPE1 (Artist)
                    tit2 = tags.get('TIT2')
                    if tit2: metadata["title"] = str(tit2)
                    
                    tpe1 = tags.get('TPE1')
                    if tpe1: metadata["artist"] = str(tpe1)
                    
                # Handle Vorbis/FLAC (Dict-like)
                else:
                    # FLAC tags are usually uppercase keys
                    if 'title' in tags: metadata["title"] = tags['title'][0]
                    elif 'TITLE' in tags: metadata["title"] = tags['TITLE'][0]
                    
                    if 'artist' in tags: metadata["artist"] = tags['artist'][0]
                    elif 'ARTIST' in tags: metadata["artist"] = tags['ARTIST'][0]

            # Lyrics Extraction
            raw_lyrics = ""
            
            # 1. Check embedded lyrics
            if isinstance(audio, MP3) and audio.tags:
                # ID3 USLT frames
                for key in audio.tags.keys():
                    if key.startswith("USLT"):
                        text = audio.tags[key].text
                        if text and text.strip(): # Check if not empty
                            raw_lyrics = text
                            metadata["has_embedded_lyrics"] = True
                        break
            elif isinstance(audio, FLAC) and audio.tags:
                # Vorbis LYRICS tag
                if 'LYRICS' in audio.tags:
                    text = audio.tags['LYRICS'][0]
                    if text and text.strip():
                        raw_lyrics = text
                        metadata["has_embedded_lyrics"] = True
                elif 'lyrics' in audio.tags:
                    text = audio.tags['lyrics'][0]
                    if text and text.strip():
                        raw_lyrics = text
                        metadata["has_embedded_lyrics"] = True
            
            # 2. Check external .lrc file if no embedded lyrics found
            if not raw_lyrics:
                lrc_path = os.path.splitext(file_path)[0] + ".lrc"
                if os.path.exists(lrc_path):
                    try:
                        with open(lrc_path, 'r', encoding='utf-8') as f:
                            raw_lyrics = f.read()
                    except UnicodeDecodeError:
                        # Try gbk common in Chinese environment
                        try:
                            with open(lrc_path, 'r', encoding='gbk') as f:
                                raw_lyrics = f.read()
                        except:
                            print(f"Failed to decode lyrics file: {lrc_path}")
            
            if raw_lyrics:
                metadata["lyrics"] = parse_lrc(raw_lyrics)

    except Exception as e:
        print(f"Error reading metadata for {file_path}: {e}")
        
    return metadata
