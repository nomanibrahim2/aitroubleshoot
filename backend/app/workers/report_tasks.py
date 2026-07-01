"""
NetMind AI — Celery Background Report Tasks
Generates PDF reports from analysis histories.
"""

import asyncio
import os
from app.workers.celery_app import celery_app
from app.models.database import async_session_factory
from app.repositories.repositories import ReportRepository, AnalysisRepository
from app.ai.engine import ai_engine
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

@celery_app.task(name="app.workers.report_tasks.generate_pdf_report", bind=True)
def generate_pdf_report(self, report_id: str, user_id: str, analysis_ids: list[str]):
    """Celery task to generate PDF reports in the background."""
    logger.info("Starting background report task", task_id=self.request.id, report_id=report_id)
    
    loop = asyncio.get_event_loop()
    if loop.is_running():
        coro = _execute_report_generation(report_id, user_id, analysis_ids)
        future = asyncio.run_coroutine_threadsafe(coro, loop)
        result = future.result()
    else:
        result = loop.run_until_complete(_execute_report_generation(report_id, user_id, analysis_ids))
        
    return result

async def _execute_report_generation(report_id: str, user_id: str, analysis_ids: list[str]):
    async with async_session_factory() as session:
        report_repo = ReportRepository(session)
        analysis_repo = AnalysisRepository(session)
        
        await report_repo.update(report_id, status="generating")
        
        # Load analyses
        findings = []
        for aid in analysis_ids:
            analysis = await analysis_repo.get_by_id(aid)
            if analysis and analysis.user_id == user_id:
                findings.append({
                    "title": analysis.title,
                    "severity": analysis.severity,
                    "summary": analysis.summary,
                    "root_cause": analysis.root_cause,
                    "fix_steps": analysis.fix_steps
                })
                
        if not findings:
            await report_repo.update(report_id, status="failed", error_message="No valid analyses found")
            await session.commit()
            return
            
        try:
            # Generate markdown/json contents from AI
            findings_str = ""
            for idx, f in enumerate(findings):
                findings_str += f"\n### Finding {idx+1}: {f['title']}\n"
                findings_str += f"- Severity: {f['severity']}\n"
                findings_str += f"- Summary: {f['summary']}\n"
                findings_str += f"- Root Cause: {f['root_cause']}\n"
                findings_str += f"- Remediation: {', '.join(f['fix_steps'] or [])}\n"
                
            report_prompt = f"""Generate a professional, publication-quality NetMind AI Troubleshooting Report based on these findings:
{findings_str}
"""
            # Call AI or use mock data
            report_md = await ai_engine.chat([{"role": "user", "content": report_prompt}])
            content_text = report_md.get("content", "Failed to generate report content")
            
            # Save PDF file (dummy PDF write or basic HTML-to-PDF if reportlab is available)
            os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
            file_name = f"report_{report_id}.pdf"
            file_path = os.path.join(settings.UPLOAD_DIR, file_name)
            
            # Simple PDF write mock (write HTML/Text report for demo, using pdf generators)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content_text) # For demo, we store it as text or HTML
                
            await report_repo.update(
                report_id,
                status="completed",
                file_path=file_path,
                file_size=len(content_text),
                content={"markdown": content_text}
            )
            await session.commit()
            logger.info("Report task completed", report_id=report_id)
        except Exception as e:
            logger.error("Report task failed", error=str(e), report_id=report_id)
            await report_repo.update(report_id, status="failed", error_message=str(e))
            await session.commit()
            raise
