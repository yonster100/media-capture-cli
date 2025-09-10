"""Basic tests for media capture CLI."""

import pytest
from pathlib import Path
from media_capture.sources import MediaSource, SourcesCatalog, MediaCaptureConfig
from media_capture.utils import sanitize_filename, format_duration


def test_media_source_creation():
    """Test basic MediaSource creation."""
    source = MediaSource(
        id="test_radio",
        provider="radio",
        name="Test Radio",
        stream_url="https://example.com/stream.mp3",
        enabled=True,
        license_granted=True,
        langs_hint=["en"]
    )
    
    assert source.id == "test_radio"
    assert source.provider == "radio"
    assert source.enabled is True
    assert source.license_granted is True


def test_sources_catalog_filtering():
    """Test source filtering functionality."""
    sources = [
        MediaSource(id="radio1", provider="radio", enabled=True, license_granted=True),
        MediaSource(id="radio2", provider="radio", enabled=False, license_granted=True),
        MediaSource(id="youtube1", provider="youtube", enabled=True, license_granted=False),
    ]
    
    catalog = SourcesCatalog(sources)
    
    # Test provider filtering
    radio_sources = catalog.get_by_provider("radio")
    assert len(radio_sources) == 2
    
    # Test licensed sources
    licensed = catalog.get_licensed_sources()
    assert len(licensed) == 2
    
    # Test enabled sources
    enabled = catalog.get_enabled_sources()
    assert len(enabled) == 2


def test_media_capture_config():
    """Test MediaCaptureConfig creation."""
    config = MediaCaptureConfig(
        sources_file=Path("test.yaml"),
        output_dir=Path("./output"),
        max_parallel=10
    )
    
    assert config.max_parallel == 10
    assert isinstance(config.output_dir, Path)


def test_sanitize_filename():
    """Test filename sanitization."""
    assert sanitize_filename("test<>file.mp3") == "test__file.mp3"
    assert sanitize_filename("normal_file.mp3") == "normal_file.mp3"
    assert sanitize_filename("") == "unnamed"


def test_format_duration():
    """Test duration formatting."""
    assert format_duration(30) == "30s"
    assert format_duration(90) == "1m 30s"
    assert format_duration(3661) == "1h 1m 1s"


@pytest.mark.asyncio
async def test_async_functionality():
    """Test that async functionality works."""
    import asyncio
    
    async def dummy_async():
        await asyncio.sleep(0.01)
        return "success"
    
    result = await dummy_async()
    assert result == "success"
