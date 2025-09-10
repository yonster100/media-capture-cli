"""Media capture worker for individual sources."""

import asyncio
import logging
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from .sources import MediaSource, MediaCaptureConfig
from .utils import ensure_directory, get_output_path, sanitize_filename


logger = logging.getLogger(__name__)


class MediaWorker:
    """Worker for capturing media from a single source."""
    
    def __init__(self, source: MediaSource, config: MediaCaptureConfig):
        self.source = source
        self.config = config
        self.is_running = False
        self.start_time: Optional[datetime] = None
        self.last_activity: Optional[datetime] = None
        self.error_count = 0
        self.output_path = get_output_path(config.output_dir, source.id, source.provider)
        self._process: Optional[subprocess.Popen] = None
        self._task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Start the media capture worker."""
        if self.is_running:
            logger.warning(f"Worker {self.source.id} is already running")
            return
        
        logger.info(f"Starting worker for {self.source.id} ({self.source.provider})")
        
        # Ensure output directory exists
        ensure_directory(self.output_path)
        
        self.is_running = True
        self.start_time = datetime.now()
        self.last_activity = datetime.now()
        
        # Start the appropriate capture method
        if self.source.provider == "radio":
            self._task = asyncio.create_task(self._capture_radio())
        elif self.source.provider in ["youtube", "youtube_channel"]:
            self._task = asyncio.create_task(self._capture_youtube())
        elif self.source.provider == "http_file":
            self._task = asyncio.create_task(self._capture_http_file())
        else:
            logger.error(f"Unsupported provider: {self.source.provider}")
            self.is_running = False
            return
        
        logger.info(f"Worker {self.source.id} started")
    
    async def stop(self) -> None:
        """Stop the media capture worker."""
        if not self.is_running:
            return
        
        logger.info(f"Stopping worker for {self.source.id}")
        self.is_running = False
        
        # Cancel the task
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        
        # Terminate the process if running
        if self._process and self._process.poll() is None:
            self._process.terminate()
            try:
                await asyncio.wait_for(
                    asyncio.create_task(self._wait_for_process()), 
                    timeout=5.0
                )
            except asyncio.TimeoutError:
                logger.warning(f"Force killing process for {self.source.id}")
                self._process.kill()
        
        logger.info(f"Worker {self.source.id} stopped")
    
    async def _wait_for_process(self) -> None:
        """Wait for process to terminate."""
        if self._process:
            while self._process.poll() is None:
                await asyncio.sleep(0.1)
    
    async def _capture_radio(self) -> None:
        """Capture radio stream."""
        while self.is_running:
            try:
                timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
                output_file = self.output_path / f"{timestamp}.flac"
                
                cmd = [
                    "ffmpeg",
                    "-i", self.source.stream_url,
                    "-t", str(self.config.segment_seconds),
                    "-c:a", "flac",
                    "-ar", "16000",
                    "-ac", "1",
                    "-y",  # Overwrite output files
                    str(output_file)
                ]
                
                logger.info(f"Starting radio capture: {self.source.id} -> {output_file.name}")
                
                self._process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                # Wait for process to complete
                stdout, stderr = self._process.communicate()
                
                if self._process.returncode == 0:
                    logger.info(f"Successfully captured segment for {self.source.id}")
                    self.last_activity = datetime.now()
                    self.error_count = 0
                else:
                    logger.error(f"FFmpeg error for {self.source.id}: {stderr}")
                    self.error_count += 1
                
                self._process = None
                
                # Break if we should stop
                if not self.is_running:
                    break
                
                # Small delay before next segment
                await asyncio.sleep(1)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in radio capture for {self.source.id}: {e}")
                self.error_count += 1
                await asyncio.sleep(10)  # Wait before retry
    
    async def _capture_youtube(self) -> None:
        """Capture YouTube content."""
        try:
            url = self.source.youtube_url or self.source.channel_url
            if not url:
                logger.error(f"No URL specified for YouTube source {self.source.id}")
                return
            
            output_template = str(self.output_path / "%(title)s.%(ext)s")
            
            cmd = [
                "yt-dlp",
                "--extract-audio",
                "--audio-format", "flac",
                "--audio-quality", "0",  # Best quality
                "--output", output_template,
                url
            ]
            
            # Add playlist options for channels
            if self.source.provider == "youtube_channel":
                cmd.extend(["--yes-playlist", "--playlist-end", "10"])  # Limit to 10 videos
            
            logger.info(f"Starting YouTube capture: {self.source.id}")
            
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = self._process.communicate()
            
            if self._process.returncode == 0:
                logger.info(f"Successfully captured YouTube content for {self.source.id}")
                self.last_activity = datetime.now()
            else:
                logger.error(f"yt-dlp error for {self.source.id}: {stderr}")
                self.error_count += 1
            
            self._process = None
            
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error in YouTube capture for {self.source.id}: {e}")
            self.error_count += 1
    
    async def _capture_http_file(self) -> None:
        """Capture HTTP file."""
        try:
            if not self.source.file_url:
                logger.error(f"No file URL specified for {self.source.id}")
                return
            
            # Extract filename from URL or use source ID
            filename = self.source.file_url.split('/')[-1]
            if not filename or '.' not in filename:
                filename = f"{self.source.id}.mp3"
            
            filename = sanitize_filename(filename)
            output_file = self.output_path / filename
            
            cmd = [
                "curl",
                "-L",  # Follow redirects
                "-o", str(output_file),
                "--fail",  # Fail on HTTP errors
                "--connect-timeout", "30",
                "--max-time", "3600",  # 1 hour max
                self.source.file_url
            ]
            
            logger.info(f"Starting HTTP file download: {self.source.id} -> {filename}")
            
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = self._process.communicate()
            
            if self._process.returncode == 0:
                logger.info(f"Successfully downloaded file for {self.source.id}")
                self.last_activity = datetime.now()
            else:
                logger.error(f"curl error for {self.source.id}: {stderr}")
                self.error_count += 1
            
            self._process = None
            
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error in HTTP file capture for {self.source.id}: {e}")
            self.error_count += 1
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the worker."""
        return {
            "source_id": self.source.id,
            "provider": self.source.provider,
            "is_running": self.is_running,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None,
            "error_count": self.error_count,
            "has_process": self._process is not None,
        }
    
    async def health_check(self) -> bool:
        """Perform health check on the worker."""
        if not self.is_running:
            return False
        
        # Check if process is still running (for ongoing captures)
        if self._process and self._process.poll() is not None:
            # Process has terminated
            return False
        
        # Check if we've had recent activity (for radio streams)
        if self.source.provider == "radio" and self.last_activity:
            inactive_time = datetime.now() - self.last_activity
            if inactive_time.total_seconds() > self.config.segment_seconds * 2:
                return False
        
        return True
