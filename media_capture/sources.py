"""Source management and configuration for media capture."""

import yaml
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class MediaSource(BaseModel):
    """Represents a media source for capture."""
    
    id: str = Field(..., description="Unique identifier for the source")
    provider: str = Field(..., description="Provider type (radio, youtube, etc.)")
    name: Optional[str] = Field(None, description="Human-readable name")
    enabled: bool = Field(True, description="Whether source is enabled")
    license_granted: bool = Field(False, description="Whether permission is granted")
    
    # Provider-specific fields
    stream_url: Optional[str] = Field(None, description="Stream URL for radio sources")
    youtube_url: Optional[str] = Field(None, description="YouTube URL")
    channel_url: Optional[str] = Field(None, description="YouTube channel URL")
    file_url: Optional[str] = Field(None, description="Direct file URL")
    
    # Metadata
    langs_hint: List[str] = Field(default_factory=list, description="Language hints")
    description: Optional[str] = Field(None, description="Source description")
    tags: List[str] = Field(default_factory=list, description="Source tags")
    
    class Config:
        extra = "allow"  # Allow additional fields


@dataclass
class MediaCaptureConfig:
    """Configuration for media capture system."""
    
    sources_file: Path
    output_dir: Path
    state_dir: Path = Path("./state")
    logs_dir: Path = Path("./logs")
    max_parallel: int = 20
    segment_seconds: int = 3600
    dry_run: bool = False
    enable_external_downloads: bool = False
    enable_ytdlp: bool = False
    
    def __post_init__(self):
        """Ensure directories are Path objects."""
        self.sources_file = Path(self.sources_file)
        self.output_dir = Path(self.output_dir)
        self.state_dir = Path(self.state_dir)
        self.logs_dir = Path(self.logs_dir)


class SourcesCatalog:
    """Manages a collection of media sources."""
    
    def __init__(self, sources: List[MediaSource]):
        self.sources = sources
    
    @classmethod
    def from_yaml(cls, config_path: Path) -> "SourcesCatalog":
        """Load sources from YAML configuration file."""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            if not data or 'sources' not in data:
                raise ValueError("Configuration file must contain 'sources' key")
            
            sources = []
            for source_data in data['sources']:
                try:
                    source = MediaSource(**source_data)
                    sources.append(source)
                except Exception as e:
                    raise ValueError(f"Invalid source configuration for {source_data.get('id', 'unknown')}: {e}")
            
            return cls(sources)
            
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in configuration file: {e}")
    
    def filter_sources(
        self, 
        sources: Optional[List[MediaSource]] = None,
        only: Optional[Dict[str, str]] = None, 
        exclude: Optional[Dict[str, str]] = None
    ) -> List[MediaSource]:
        """Filter sources based on criteria."""
        if sources is None:
            sources = self.sources
        
        filtered = sources[:]
        
        # Apply 'only' filters
        if only:
            filtered = [
                s for s in filtered 
                if all(getattr(s, key, None) == value for key, value in only.items())
            ]
        
        # Apply 'exclude' filters
        if exclude:
            filtered = [
                s for s in filtered 
                if not any(getattr(s, key, None) == value for key, value in exclude.items())
            ]
        
        return filtered
    
    def get_by_provider(self, provider: str) -> List[MediaSource]:
        """Get all sources for a specific provider."""
        return [s for s in self.sources if s.provider == provider]
    
    def get_licensed_sources(self) -> List[MediaSource]:
        """Get all sources with license_granted=True."""
        return [s for s in self.sources if s.license_granted]
    
    def get_enabled_sources(self) -> List[MediaSource]:
        """Get all enabled sources."""
        return [s for s in self.sources if s.enabled]
    
    def validate_sources(self) -> Dict[str, List[str]]:
        """Validate all sources and return any errors."""
        errors = {}
        
        for source in self.sources:
            source_errors = []
            
            # Check required fields based on provider
            if source.provider == "radio" and not source.stream_url:
                source_errors.append("radio sources require stream_url")
            
            if source.provider == "youtube" and not source.youtube_url:
                source_errors.append("youtube sources require youtube_url")
            
            if source.provider == "youtube_channel" and not source.channel_url:
                source_errors.append("youtube_channel sources require channel_url")
            
            if source.provider == "http_file" and not source.file_url:
                source_errors.append("http_file sources require file_url")
            
            # Check for duplicate IDs
            duplicate_ids = [s.id for s in self.sources if s.id == source.id]
            if len(duplicate_ids) > 1:
                source_errors.append(f"duplicate source ID: {source.id}")
            
            if source_errors:
                errors[source.id] = source_errors
        
        return errors
