"""Supervisor for coordinating media capture workers."""

import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Any

from .sources import MediaCaptureConfig, MediaSource, SourcesCatalog
from .worker import MediaWorker
from .utils import ensure_directory


logger = logging.getLogger(__name__)


class MediaCaptureSupervisor:
    """Coordinates multiple media capture workers."""
    
    def __init__(
        self, 
        config: MediaCaptureConfig, 
        catalog: SourcesCatalog, 
        sources: List[MediaSource]
    ):
        self.config = config
        self.catalog = catalog
        self.sources = sources
        self.workers: Dict[str, MediaWorker] = {}
        self.should_stop = False
        self._semaphore = asyncio.Semaphore(config.max_parallel)
    
    async def start(self) -> None:
        """Start all workers."""
        logger.info(f"Starting supervisor with {len(self.sources)} sources")
        
        # Ensure output directories exist
        ensure_directory(self.config.output_dir)
        ensure_directory(self.config.state_dir)
        ensure_directory(self.config.logs_dir)
        
        # Create workers for each source
        tasks = []
        for source in self.sources:
            if source.enabled and source.license_granted:
                task = asyncio.create_task(self._start_worker(source))
                tasks.append(task)
        
        # Wait for all workers to start
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info(f"Started {len(self.workers)} workers")
    
    async def _start_worker(self, source: MediaSource) -> None:
        """Start a worker for a specific source."""
        async with self._semaphore:
            try:
                worker = MediaWorker(source, self.config)
                self.workers[source.id] = worker
                
                # Start the worker
                await worker.start()
                logger.info(f"Started worker for {source.id}")
                
            except Exception as e:
                logger.error(f"Failed to start worker for {source.id}: {e}")
    
    async def stop(self) -> None:
        """Stop all workers gracefully."""
        logger.info("Stopping supervisor...")
        self.should_stop = True
        
        # Stop all workers
        stop_tasks = []
        for worker in self.workers.values():
            task = asyncio.create_task(worker.stop())
            stop_tasks.append(task)
        
        if stop_tasks:
            await asyncio.gather(*stop_tasks, return_exceptions=True)
        
        self.workers.clear()
        logger.info("Supervisor stopped")
    
    def get_status(self) -> Dict[str, Any]:
        """Get status of all workers."""
        status = {
            "supervisor": {
                "total_sources": len(self.sources),
                "active_workers": len(self.workers),
                "should_stop": self.should_stop,
            },
            "workers": {}
        }
        
        for source_id, worker in self.workers.items():
            status["workers"][source_id] = worker.get_status()
        
        return status
    
    async def restart_worker(self, source_id: str) -> bool:
        """Restart a specific worker."""
        if source_id not in self.workers:
            logger.warning(f"Worker {source_id} not found")
            return False
        
        try:
            # Stop existing worker
            await self.workers[source_id].stop()
            
            # Find the source
            source = next((s for s in self.sources if s.id == source_id), None)
            if not source:
                logger.error(f"Source {source_id} not found")
                return False
            
            # Start new worker
            await self._start_worker(source)
            logger.info(f"Restarted worker for {source_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to restart worker {source_id}: {e}")
            return False
    
    async def health_check(self) -> Dict[str, bool]:
        """Perform health check on all workers."""
        health = {}
        
        for source_id, worker in self.workers.items():
            try:
                health[source_id] = await worker.health_check()
            except Exception as e:
                logger.error(f"Health check failed for {source_id}: {e}")
                health[source_id] = False
        
        return health
