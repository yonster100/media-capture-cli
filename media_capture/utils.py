"""Utility functions for media capture."""

import logging
import subprocess
import sys
from pathlib import Path
from typing import Dict, Tuple


def setup_logging(level: str = "INFO") -> None:
    """Set up logging configuration."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
        ]
    )


def validate_dependencies() -> bool:
    """Validate that required dependencies are available."""
    deps_status = check_dependencies()
    required_deps = ["ffmpeg", "ffprobe"]
    
    return all(deps_status.get(dep, (False, ""))[0] for dep in required_deps)


def check_dependencies() -> Dict[str, Tuple[bool, str]]:
    """Check availability of external dependencies."""
    deps = {
        "ffmpeg": ("ffmpeg -version", "Install with: brew install ffmpeg (macOS) or apt-get install ffmpeg (Linux)"),
        "ffprobe": ("ffprobe -version", "Install with: brew install ffmpeg (macOS) or apt-get install ffmpeg (Linux)"),
        "streamlink": ("streamlink --version", "Install with: pip install streamlink"),
        "yt-dlp": ("yt-dlp --version", "Install with: pip install yt-dlp"),
    }
    
    results = {}
    
    for name, (cmd, install_msg) in deps.items():
        try:
            result = subprocess.run(
                cmd.split(), 
                capture_output=True, 
                text=True,
                timeout=10
            )
            available = result.returncode == 0
            message = "" if available else install_msg
        except (FileNotFoundError, subprocess.TimeoutExpired):
            available = False
            message = install_msg
        except Exception:
            available = False
            message = f"Error checking {name}"
        
        results[name] = (available, message)
    
    return results


def ensure_directory(path: Path) -> None:
    """Ensure directory exists, creating it if necessary."""
    path.mkdir(parents=True, exist_ok=True)


def get_output_path(base_dir: Path, source_id: str, provider: str) -> Path:
    """Get output path for a source."""
    if provider == "radio":
        return base_dir / "radio" / source_id
    elif provider in ["youtube", "youtube_channel"]:
        return base_dir / "assets" / provider
    else:
        return base_dir / "assets" / "downloads"


def format_duration(seconds: int) -> str:
    """Format duration in seconds to human-readable string."""
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    if hours > 0:
        return f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        return f"{minutes}m {seconds}s"
    else:
        return f"{seconds}s"


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe filesystem usage."""
    import re
    
    # Replace problematic characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove multiple underscores
    sanitized = re.sub(r'_{2,}', '_', sanitized)
    
    # Remove leading/trailing underscores and spaces
    sanitized = sanitized.strip('_ ')
    
    # Limit length
    if len(sanitized) > 200:
        sanitized = sanitized[:200]
    
    return sanitized or "unnamed"


def get_file_size(path: Path) -> int:
    """Get file size in bytes, return 0 if file doesn't exist."""
    try:
        return path.stat().st_size
    except (FileNotFoundError, OSError):
        return 0


def is_audio_file(path: Path) -> bool:
    """Check if file is an audio file based on extension."""
    audio_extensions = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.wma'}
    return path.suffix.lower() in audio_extensions


def is_video_file(path: Path) -> bool:
    """Check if file is a video file based on extension."""
    video_extensions = {'.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'}
    return path.suffix.lower() in video_extensions
