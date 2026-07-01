"""
NetMind AI — Celery Background Analysis Tasks
"""

import asyncio
from app.workers.celery_app import celery_app
from app.models.database import async_session_factory
from app.services.analysis_service import AnalysisService
from app.core.logging import get_logger

logger = get_logger(__name__)

@celery_app.task(name="app.workers.analysis_tasks.run_background_analysis", bind=True)
def run_background_analysis(self, user_id: str, raw_input: str, input_type: str, command: str | None = None, title: str | None = None):
    """Celery task to run network analysis in the background."""
    logger.info("Starting background analysis task", task_id=self.request.id, user_id=user_id)
    
    # Run async function in synchronous Celery worker
    loop = asyncio.get_event_loop()
    if loop.is_running():
        # In case loop is already running
        coro = _execute_analysis(user_id, raw_input, input_type, command, title)
        future = asyncio.run_coroutine_threadsafe(coro, loop)
        result = future.result()
    else:
        result = loop.run_until_complete(_execute_analysis(user_id, raw_input, input_type, command, title))
        
    return result

async def _execute_analysis(user_id: str, raw_input: str, input_type: str, command: str | None, title: str | None):
    async with async_session_factory() as session:
        service = AnalysisService(session)
        analysis_res = await service.create_analysis(
            user_id=user_id,
            raw_input=raw_input,
            input_type=input_type,
            input_command=command,
            title=title
        )
        await session.commit()
        return analysis_res
