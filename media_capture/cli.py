"""Main CLI interface for Media Capture."""

import asyncio
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from . import __version__

console = Console()

# Create the main Typer app
app = typer.Typer(
    name="media-capture",
    help="Professional-grade CLI tool for multi-source media ingestion",
    no_args_is_help=True,
    rich_markup_mode="rich",
)


def run_async_command(coro):
    """Helper to run async commands."""
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    return asyncio.run(coro)


def parse_selector(selector: str) -> Tuple[str, str]:
    """Parse selector string like 'provider=youtube' into key, value."""
    if "=" not in selector:
        raise typer.BadParameter(f"Selector must be in format 'key=value', got: {selector}")
    key, value = selector.split("=", 1)
    return key.strip(), value.strip()


def parse_selectors(selectors: List[str]) -> Dict[str, str]:
    """Parse list of selectors into dictionary."""
    result = {}
    for selector in selectors:
        key, value = parse_selector(selector)
        result[key] = value
    return result


@app.command()
def run(
    config: Path = typer.Option(..., "--config", "-c", help="Path to sources configuration file", exists=True),
    output_dir: Path = typer.Option(..., "--out", "-o", help="Output directory for captured media files"),
    state_dir: Path = typer.Option(Path("./state"), "--state", help="Directory for worker state files"),
    logs_dir: Path = typer.Option(Path("./logs"), "--logs", help="Directory for log files"),
    max_parallel: int = typer.Option(20, "--max-parallel", "-p", help="Maximum number of parallel workers", min=1, max=100),
    segment_seconds: int = typer.Option(3600, "--segment-seconds", help="Duration of each audio segment in seconds", min=60),
    dry_run: bool = typer.Option(False, "--dry-run", help="Show intended actions without actually processing"),
    radio_only: bool = typer.Option(False, "--radio-only", help="Only process radio sources"),
    enable_youtube: bool = typer.Option(False, "--enable-youtube", help="Enable YouTube downloads"),
    limit: Optional[int] = typer.Option(None, "--limit", help="Maximum number of items to process", min=1),
    only: List[str] = typer.Option([], "--only", help="Only process sources matching criteria (key=value)"),
    exclude: List[str] = typer.Option([], "--exclude", help="Exclude sources matching criteria (key=value)"),
    log_level: str = typer.Option("INFO", "--log-level", help="Logging level", case_sensitive=False),
) -> None:
    """Run the media capture system."""
    return run_async_command(run_async(
        config, output_dir, state_dir, logs_dir, max_parallel, 
        segment_seconds, dry_run, radio_only, enable_youtube,
        limit, only, exclude, log_level
    ))


async def run_async(
    config: Path,
    output_dir: Path,
    state_dir: Path,
    logs_dir: Path,
    max_parallel: int,
    segment_seconds: int,
    dry_run: bool,
    radio_only: bool,
    enable_youtube: bool,
    limit: Optional[int],
    only: List[str],
    exclude: List[str],
    log_level: str,
) -> None:
    """Async implementation of run command."""
    from .sources import MediaCaptureConfig, SourcesCatalog
    from .supervisor import MediaCaptureSupervisor
    from .utils import setup_logging, validate_dependencies
    
    # Set up logging
    setup_logging(log_level.upper())
    
    # Set environment variables for YouTube if enabled
    if enable_youtube:
        os.environ["ENABLE_EXTERNAL_DOWNLOADS"] = "true"
        os.environ["ENABLE_YTDLP"] = "true"
        console.print("[blue]YouTube downloads enabled[/blue]")
    
    if dry_run:
        console.print("[yellow]DRY RUN MODE: No actual processing will occur[/yellow]")
    
    # Validate dependencies
    if not validate_dependencies():
        console.print("[red]Dependency validation failed. Run 'media-capture check-deps' for details.[/red]")
        raise typer.Exit(1)
    
    # Load sources catalog
    try:
        catalog = SourcesCatalog.from_yaml(config)
        console.print(f"[green]Loaded {len(catalog.sources)} sources from {config}[/green]")
    except Exception as e:
        console.print(f"[red]Error loading sources file: {e}[/red]")
        raise typer.Exit(1)
    
    # Filter sources
    sources = catalog.sources
    
    if radio_only:
        sources = [s for s in sources if s.provider == "radio"]
        console.print(f"[blue]Radio-only mode: {len(sources)} radio sources[/blue]")
    
    # Parse selectors and apply filters
    only_criteria = parse_selectors(only) if only else None
    exclude_criteria = parse_selectors(exclude) if exclude else None
    
    if only_criteria or exclude_criteria:
        sources = catalog.filter_sources(sources, only=only_criteria, exclude=exclude_criteria)
    
    # Only process licensed sources
    licensed_sources = [s for s in sources if getattr(s, 'license_granted', False)]
    
    if not licensed_sources:
        console.print("[red]No licensed sources found[/red]")
        console.print("[yellow]Set license_granted=true in your config for sources you have permission to use[/yellow]")
        raise typer.Exit(1)
    
    console.print(f"[blue]Processing {len(licensed_sources)} licensed sources[/blue]")
    
    # Show what will be processed
    if dry_run or len(licensed_sources) <= 10:
        console.print("\n[blue]Sources to process:[/blue]")
        for source in licensed_sources:
            provider_emoji = {"radio": "📻", "youtube": "🎥", "youtube_channel": "📺"}.get(source.provider, "📄")
            console.print(f"  {provider_emoji} {source.id} ({source.provider})")
    
    if dry_run:
        console.print(f"\n[green]Dry run complete - would process {len(licensed_sources)} sources[/green]")
        return
    
    # Apply limit if specified
    if limit:
        licensed_sources = licensed_sources[:limit]
        console.print(f"[yellow]Limited to first {len(licensed_sources)} sources[/yellow]")
    
    # Create configuration
    media_config = MediaCaptureConfig(
        sources_file=config,
        output_dir=output_dir,
        state_dir=state_dir,
        logs_dir=logs_dir,
        max_parallel=max_parallel,
        segment_seconds=segment_seconds,
        dry_run=False,
        enable_external_downloads=enable_youtube,
        enable_ytdlp=enable_youtube,
    )
    
    # Create and start supervisor
    supervisor = MediaCaptureSupervisor(media_config, catalog, licensed_sources)
    
    try:
        console.print("[blue]Starting media capture supervisor...[/blue]")
        await supervisor.start()
        
        # Keep running until interrupted
        while not supervisor.should_stop:
            await asyncio.sleep(5)
            
            # Show periodic status
            status = supervisor.get_status()
            active = status.get("active_workers", 0)
            total = status.get("total_sources", len(licensed_sources))
            console.print(f"[dim]Active workers: {active}/{total}[/dim]")
            
    except KeyboardInterrupt:
        console.print("\n[yellow]Received interrupt signal, shutting down gracefully...[/yellow]")
    except Exception as e:
        console.print(f"[red]Error during capture: {e}[/red]")
        raise typer.Exit(1)
    finally:
        await supervisor.stop()
        console.print("[green]Media capture stopped[/green]")


@app.command()
def status(
    config: Path = typer.Option(..., "--config", "-c", help="Path to sources configuration file", exists=True),
    provider_filter: Optional[str] = typer.Option(None, "--provider", help="Filter by provider type"),
    refresh: int = typer.Option(0, "--refresh", "-r", help="Auto-refresh interval in seconds", min=0),
) -> None:
    """Display status of media capture sources."""
    return run_async_command(status_async(config, provider_filter, refresh))


async def status_async(config: Path, provider_filter: Optional[str], refresh: int) -> None:
    """Async status implementation."""
    from .sources import SourcesCatalog
    
    try:
        catalog = SourcesCatalog.from_yaml(config)
    except Exception as e:
        console.print(f"[red]Error loading sources file: {e}[/red]")
        raise typer.Exit(1)
    
    try:
        if refresh > 0:
            import time
            while True:
                console.clear()
                await _display_status(catalog, provider_filter)
                time.sleep(refresh)
        else:
            await _display_status(catalog, provider_filter)
    except KeyboardInterrupt:
        console.print("\n[yellow]Status display interrupted[/yellow]")


async def _display_status(catalog, provider_filter: Optional[str]) -> None:
    """Display status of all sources."""
    sources = catalog.sources
    if provider_filter:
        sources = [s for s in sources if s.provider == provider_filter]
    
    table = Table(title="Media Capture Sources Status")
    table.add_column("ID", style="cyan")
    table.add_column("Provider", style="blue") 
    table.add_column("Name", style="white", max_width=30)
    table.add_column("Status", justify="center")
    table.add_column("License", justify="center")
    
    for source in sources:
        # Determine status
        if not getattr(source, 'enabled', True):
            status = Text("⏸ Disabled", style="dim")
        elif not getattr(source, 'license_granted', False):
            status = Text("🚫 No License", style="red")
        else:
            status = Text("✓ Ready", style="green")
        
        # License status
        license_granted = getattr(source, 'license_granted', False)
        license_status = "✓" if license_granted else "✗"
        license_style = "green" if license_granted else "red"
        
        # Name
        name = getattr(source, 'name', source.id)
        if len(name) > 30:
            name = name[:27] + "..."
        
        table.add_row(
            source.id,
            source.provider,
            name,
            status,
            Text(license_status, style=license_style),
        )
    
    console.print(table)
    
    # Summary
    total_sources = len(sources)
    enabled_sources = len([s for s in sources if getattr(s, 'enabled', True)])
    licensed_sources = len([s for s in sources if getattr(s, 'license_granted', False)])
    
    console.print(f"\n[blue]Summary:[/blue] {enabled_sources}/{total_sources} enabled, {licensed_sources}/{total_sources} licensed")


@app.command(name="check-deps")
def check_deps() -> None:
    """Check required dependencies."""
    from .utils import check_dependencies
    
    console.print("[blue]Checking dependencies...[/blue]\n")
    
    deps_status = check_dependencies()
    
    for name, (available, message) in deps_status.items():
        if available:
            console.print(f"[green]✓ {name} found[/green]")
        else:
            console.print(f"[red]✗ {name} not found[/red]")
            if message:
                console.print(f"  [dim]{message}[/dim]")
    
    all_available = all(status[0] for status in deps_status.values())
    
    console.print()
    if all_available:
        console.print("[green]🎉 All dependencies ready![/green]")
    else:
        console.print("[yellow]⚠️ Some dependencies missing - install them before proceeding[/yellow]")
        
        # Show capability summary
        console.print("\n[blue]Available capabilities:[/blue]")
        basic_deps = ["ffmpeg", "ffprobe"]
        if all(deps_status.get(dep, (False, ""))[0] for dep in basic_deps):
            console.print("[green]📻 Radio capture ready[/green]")
        
        if deps_status.get("yt-dlp", (False, ""))[0]:
            console.print("[green]🎥 YouTube capture ready[/green]")


@app.command()
def providers() -> None:
    """List all available providers and their capabilities."""
    console.print("[blue]Available Media Providers:[/blue]\n")
    
    providers_info = [
        {
            "name": "radio",
            "emoji": "📻",
            "description": "Live radio stream recording with automatic segmentation",
            "requirements": ["ffmpeg", "stream_url"],
        },
        {
            "name": "youtube", 
            "emoji": "🎥",
            "description": "YouTube video downloading with audio extraction",
            "requirements": ["yt-dlp", "license_granted=true", "--enable-youtube flag"],
        },
        {
            "name": "youtube_channel",
            "emoji": "📺", 
            "description": "Bulk YouTube channel processing",
            "requirements": ["yt-dlp", "license_granted=true", "--enable-youtube flag"],
        },
        {
            "name": "http_file",
            "emoji": "🔗",
            "description": "Direct HTTP file downloads with resume support",
            "requirements": ["license_granted=true"],
        },
    ]
    
    for provider in providers_info:
        console.print(f"{provider['emoji']} [cyan]{provider['name']}[/cyan]")
        console.print(f"  {provider['description']}")
        console.print(f"  Requirements: {', '.join(provider['requirements'])}")
        console.print()


@app.callback()
def main(
    version: bool = typer.Option(False, "--version", "-v", help="Show version and exit"),
) -> None:
    """Media Capture CLI: Professional multi-source media ingestion tool."""
    if version:
        console.print(f"media-capture {__version__}")
        raise typer.Exit()


if __name__ == "__main__":
    app()
