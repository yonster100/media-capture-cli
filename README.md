# Media Capture CLI

**Professional-grade command-line tool for multi-source media ingestion and processing**

A robust, production-ready CLI application for capturing and processing audio/video content from multiple sources including live radio streams, YouTube videos, podcasts, and direct media files. Built with Python and designed for scalability, reliability, and ease of use.

## 🚀 Features

### Multi-Source Support
- **📻 Live Radio Streams**: Continuous recording with automatic segmentation
- **🎥 YouTube Integration**: Video/playlist downloading with audio extraction
- **📱 Social Media**: TikTok video processing
- **📡 RSS/Podcasts**: Feed-based content with incremental sync
- **🔗 Direct Downloads**: HTTP file downloads with resume support

### Professional Features
- **Async Processing**: High-performance concurrent downloads
- **Smart Dependency Management**: Automatic environment configuration
- **Quality Control**: Audio format normalization and validation
- **Progress Monitoring**: Real-time status updates and logging
- **Error Recovery**: Robust retry mechanisms and graceful degradation
- **Configuration Management**: YAML-based source configuration

### CLI Interface
- **Intuitive Commands**: Simple, memorable command structure
- **Rich Output**: Colorized terminal output with progress indicators
- **Flexible Filtering**: Advanced source selection and exclusion
- **Dry Run Mode**: Preview operations before execution

## 📦 Installation

### Prerequisites
```bash
# macOS
brew install ffmpeg
pip install poetry

# Linux
sudo apt-get install ffmpeg
pip install poetry
```

### Install from Source
```bash
git clone https://github.com/yonighansah/media-capture-cli.git
cd media-capture-cli
poetry install
```

### Verify Installation
```bash
media-capture check-deps
```

## 🎯 Quick Start

### Basic Usage
```bash
# Check available sources
media-capture status --config examples/sample-sources.yaml

# Start radio capture
media-capture run \
  --config examples/sample-sources.yaml \
  --out ./captured-media \
  --radio-only

# Include YouTube downloads
media-capture run \
  --config examples/sample-sources.yaml \
  --out ./captured-media \
  --enable-youtube
```

### Advanced Usage
```bash
# Dry run with filtering
media-capture run \
  --config sources.yaml \
  --out ./output \
  --dry-run \
  --only provider=radio \
  --max-parallel 5

# Monitor status with auto-refresh
media-capture status \
  --config sources.yaml \
  --refresh 30

# Resolve live stream URLs
media-capture resolve-urls \
  --sources sources.yaml \
  --update
```

## 📋 Command Reference

### Core Commands

| Command | Description | Example |
|---------|-------------|---------|
| `run` | Start media capture | `media-capture run -c config.yaml -o ./output` |
| `status` | Show source status | `media-capture status -c config.yaml` |
| `check-deps` | Verify dependencies | `media-capture check-deps` |
| `resolve-urls` | Find live stream URLs | `media-capture resolve-urls -s sources.yaml` |
| `providers` | List available providers | `media-capture providers` |

### Key Options

| Option | Description | Default |
|--------|-------------|---------|
| `--config, -c` | Sources configuration file | Required |
| `--out, -o` | Output directory | Required |
| `--max-parallel` | Concurrent workers | 20 |
| `--dry-run` | Preview without execution | False |
| `--radio-only` | Only process radio sources | False |
| `--enable-youtube` | Enable YouTube downloads | False |

## ⚙️ Configuration

### Source Configuration (YAML)
```yaml
sources:
  - id: example_radio
    provider: radio
    name: "Example FM"
    stream_url: "https://stream.example.com/live"
    enabled: true
    license_granted: true
    langs_hint: ["en"]
    
  - id: example_youtube
    provider: youtube
    name: "Example Channel"
    youtube_url: "https://youtube.com/watch?v=..."
    enabled: true
    license_granted: true
    langs_hint: ["en"]
```

### Environment Variables
```bash
# Enable external downloads
export ENABLE_EXTERNAL_DOWNLOADS=true
export ENABLE_YTDLP=true

# Logging level
export LOG_LEVEL=INFO
```

## 🏗️ Architecture

### Core Components
- **CLI Layer**: Typer-based command interface with rich output
- **Source Management**: Flexible provider system for different media types
- **Worker System**: Async task management with parallel processing
- **Audio Processing**: FFmpeg integration for format conversion
- **Configuration**: YAML-based source definitions with validation

### Supported Providers
- `radio`: Live stream recording with segmentation
- `youtube`: Video downloading via yt-dlp
- `youtube_channel`: Bulk channel processing
- `tiktok`: Social media video capture
- `rss`: Podcast/feed processing
- `http_file`: Direct file downloads

## 📊 Output Format

### Directory Structure
```
output/
├── radio/
│   ├── station_name/
│   │   ├── 2024-01-15_00-00-00.flac
│   │   └── 2024-01-15_01-00-00.flac
├── assets/
│   ├── youtube/
│   └── downloads/
└── manifests/
    └── processing_logs.json
```

### Audio Specifications
- **Format**: FLAC 16kHz mono (optimized for ML)
- **Segmentation**: Configurable duration (default: 1 hour)
- **Quality**: Broadcast-quality with validation
- **Metadata**: Rich tagging with source information

## 🛠️ Development

### Setup Development Environment
```bash
git clone https://github.com/yonighansah/media-capture-cli.git
cd media-capture-cli
poetry install --with dev
```

### Code Quality
```bash
# Linting and formatting
poetry run ruff check .
poetry run black .
poetry run mypy .

# Testing
poetry run pytest
poetry run pytest --cov=media_capture
```

### Project Structure
```
media_capture/
├── __init__.py          # Package initialization
├── cli.py              # Main CLI interface
├── sources.py          # Source management
├── worker.py           # Async worker system
├── supervisor.py       # Process coordination
├── providers/          # Media provider implementations
├── resolver/           # URL resolution utilities
└── utils.py           # Common utilities
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guidelines
- Add tests for new features
- Update documentation for API changes
- Use type hints throughout

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🏆 Technical Highlights

### Performance Features
- **Async Architecture**: Built on asyncio for high concurrency
- **Resource Management**: Intelligent worker pooling and memory management
- **Error Handling**: Comprehensive retry logic and graceful degradation
- **Monitoring**: Real-time progress tracking and detailed logging

### Production Ready
- **Configuration Management**: Flexible YAML-based configuration
- **Dependency Validation**: Automatic environment checking
- **Cross-Platform**: Works on macOS, Linux, and Windows
- **Scalable Design**: Handles hundreds of concurrent streams

### Code Quality
- **Type Safety**: Full type hints with mypy validation
- **Testing**: Comprehensive test suite with pytest
- **Documentation**: Detailed inline documentation and examples
- **Standards Compliance**: Follows Python best practices and PEP standards

---

**Built by [Yoni Ghansah](https://github.com/yonighansah)** - Demonstrating expertise in Python, CLI development, async programming, and production system design.
