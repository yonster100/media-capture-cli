# Installation Guide

## Prerequisites

### System Requirements
- Python 3.8 or higher
- FFmpeg (for audio processing)
- curl (for HTTP downloads)

### Platform-Specific Dependencies

#### macOS
```bash
# Install Homebrew if not already installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install dependencies
brew install python ffmpeg
```

#### Linux (Ubuntu/Debian)
```bash
# Update package list
sudo apt update

# Install dependencies
sudo apt install python3 python3-pip ffmpeg curl
```

#### Linux (CentOS/RHEL/Fedora)
```bash
# For CentOS/RHEL (with EPEL repository)
sudo yum install python3 python3-pip ffmpeg curl

# For Fedora
sudo dnf install python3 python3-pip ffmpeg curl
```

#### Windows
1. Install Python from [python.org](https://python.org)
2. Install FFmpeg from [ffmpeg.org](https://ffmpeg.org/download.html)
3. Add FFmpeg to your PATH

## Installation Methods

### Method 1: Install from Source (Recommended for Development)

```bash
# Clone the repository
git clone https://github.com/yonighansah/media-capture-cli.git
cd media-capture-cli

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# Install in development mode
pip install -e .

# Install optional dependencies
pip install -e ".[youtube,all]"
```

### Method 2: Install from PyPI (When Published)

```bash
# Basic installation
pip install media-capture-cli

# With optional dependencies
pip install "media-capture-cli[youtube,all]"
```

### Method 3: Install with Poetry

```bash
# Clone repository
git clone https://github.com/yonighansah/media-capture-cli.git
cd media-capture-cli

# Install Poetry if not already installed
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies
poetry install

# Install with optional dependencies
poetry install --extras "youtube all"

# Activate shell
poetry shell
```

## Verify Installation

After installation, verify everything works:

```bash
# Check if the command is available
media-capture --version

# Check dependencies
media-capture check-deps
```

Expected output:
```
✓ ffmpeg found
✓ ffprobe found
✓ streamlink found
✓ yt-dlp found

🎉 All dependencies ready!
```

## Optional Dependencies

### For YouTube Support
```bash
pip install yt-dlp
```

### For Advanced Streaming
```bash
pip install streamlink
```

### For Development
```bash
pip install pytest pytest-asyncio black ruff mypy
```

## Troubleshooting

### FFmpeg Not Found
If you get "ffmpeg not found" errors:

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt install ffmpeg  # Ubuntu/Debian
sudo yum install ffmpeg  # CentOS/RHEL
```

**Windows:**
1. Download FFmpeg from https://ffmpeg.org/download.html
2. Extract to a folder (e.g., `C:\ffmpeg`)
3. Add `C:\ffmpeg\bin` to your PATH environment variable

### Python Version Issues
Make sure you're using Python 3.8 or higher:
```bash
python --version
```

If you have multiple Python versions, you might need to use `python3`:
```bash
python3 -m pip install media-capture-cli
```

### Permission Issues
If you get permission errors during installation:

**macOS/Linux:**
```bash
pip install --user media-capture-cli
```

**Windows:**
Run Command Prompt as Administrator.

### Virtual Environment Recommended
For cleaner installations, use a virtual environment:

```bash
python -m venv media-capture-env
source media-capture-env/bin/activate  # On Windows: media-capture-env\Scripts\activate
pip install media-capture-cli
```

## Configuration

After installation, create your first configuration file:

```bash
# Copy example configuration
cp examples/sample-sources.yaml my-sources.yaml

# Edit configuration
nano my-sources.yaml  # or your preferred editor
```

See [Configuration Guide](CONFIGURATION.md) for detailed setup instructions.

## Next Steps

1. [Quick Start Guide](../README.md#quick-start)
2. [Configuration Guide](CONFIGURATION.md)
3. [Usage Examples](EXAMPLES.md)
4. [API Reference](API.md)
