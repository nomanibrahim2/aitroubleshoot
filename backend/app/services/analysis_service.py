"""
NetMind AI — Analysis Service
Core analysis pipeline: raw input → parse → AI diagnosis → structured result.
"""

import time
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.embeddings import embedding_service
from app.ai.engine import ai_engine
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.parsers import CiscoParser, LinuxParser, SyslogParser, WindowsParser
from app.repositories import AnalysisRepository

logger = get_logger(__name__)


class AnalysisService:
    """Core network analysis pipeline."""

    PARSER_MAP = {
        "cisco": CiscoParser,
        "linux": LinuxParser,
        "windows": WindowsParser,
        "syslog": SyslogParser,
    }

    def __init__(self, session: AsyncSession):
        self.repo = AnalysisRepository(session)

    async def create_analysis(
        self,
        user_id: str,
        raw_input: str,
        input_type: str,
        input_command: str | None = None,
        title: str | None = None,
    ) -> dict[str, Any]:
        """Run the full analysis pipeline."""
        start_time = time.time()

        # Step 1: Parse the input
        parsed_data = self._parse_input(raw_input, input_type, input_command)
        detected_command = parsed_data.get("command", input_command)

        # Generate title if not provided
        if not title:
            title = self._generate_title(input_type, detected_command, raw_input)

        # Step 2: Create analysis record (pending)
        analysis = await self.repo.create(
            user_id=user_id,
            title=title,
            input_type=input_type,
            input_command=detected_command,
            raw_input=raw_input,
            parsed_data=parsed_data,
            status="processing",
        )

        try:
            # Step 3: AI diagnosis
            diagnosis = await ai_engine.analyze(
                raw_input=raw_input,
                input_type=input_type,
                command=detected_command,
                parsed_data=parsed_data,
            )

            processing_time = int((time.time() - start_time) * 1000)

            # Step 4: Update analysis with results
            analysis = await self.repo.update(
                analysis.id,
                summary=diagnosis.get("summary"),
                root_cause=diagnosis.get("root_cause"),
                severity=diagnosis.get("severity", "info"),
                confidence=diagnosis.get("confidence", 0.0),
                affected_devices=diagnosis.get("affected_devices", []),
                recommended_commands=diagnosis.get("recommended_commands", []),
                fix_steps=diagnosis.get("fix_steps", []),
                verification_steps=diagnosis.get("verification", []),
                references=diagnosis.get("references", []),
                security_implications=diagnosis.get("security_implications"),
                performance_implications=diagnosis.get("performance_implications"),
                ai_model=diagnosis.get("ai_model"),
                tokens_used=diagnosis.get("tokens_used", 0),
                processing_time_ms=processing_time,
                status="completed",
            )

            # Step 5: Index for search
            try:
                await embedding_service.add_document(
                    doc_id=analysis.id,
                    text=f"{title} {diagnosis.get('summary', '')} {diagnosis.get('root_cause', '')}",
                    metadata={
                        "title": title,
                        "severity": diagnosis.get("severity", "info"),
                        "confidence": diagnosis.get("confidence", 0.0),
                        "input_type": input_type,
                        "created_at": str(analysis.created_at),
                    },
                )
            except Exception as e:
                logger.warning("Failed to index analysis", error=str(e))

            logger.info(
                "Analysis completed",
                analysis_id=analysis.id,
                severity=diagnosis.get("severity"),
                confidence=diagnosis.get("confidence"),
                processing_time_ms=processing_time,
            )

        except Exception as e:
            logger.error("Analysis failed", error=str(e), analysis_id=analysis.id)
            await self.repo.update(
                analysis.id,
                status="failed",
                error_message=str(e),
            )
            raise

        return self._to_response(analysis)

    async def get_analysis(self, analysis_id: str, user_id: str) -> dict[str, Any]:
        """Get a specific analysis."""
        analysis = await self.repo.get_by_id(analysis_id)
        if not analysis or analysis.user_id != user_id:
            raise NotFoundError("Analysis", analysis_id)
        return self._to_response(analysis)

    async def list_analyses(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 20,
        severity: str | None = None,
        input_type: str | None = None,
        favorites_only: bool = False,
    ) -> dict[str, Any]:
        """List user's analyses with filtering."""
        analyses = await self.repo.get_user_analyses(
            user_id, skip=skip, limit=limit,
            severity=severity, input_type=input_type,
            favorites_only=favorites_only,
        )
        total = await self.repo.count(filters={"user_id": user_id})
        return {
            "items": [self._to_list_item(a) for a in analyses],
            "total": total,
            "page": skip // limit + 1,
            "page_size": limit,
            "total_pages": (total + limit - 1) // limit,
            "has_next": skip + limit < total,
            "has_previous": skip > 0,
        }

    async def toggle_favorite(self, analysis_id: str, user_id: str) -> bool:
        """Toggle favorite status on an analysis."""
        analysis = await self.repo.get_by_id(analysis_id)
        if not analysis or analysis.user_id != user_id:
            raise NotFoundError("Analysis", analysis_id)
        await self.repo.update(analysis_id, is_favorite=not analysis.is_favorite)
        return not analysis.is_favorite

    async def delete_analysis(self, analysis_id: str, user_id: str) -> bool:
        """Delete an analysis."""
        analysis = await self.repo.get_by_id(analysis_id)
        if not analysis or analysis.user_id != user_id:
            raise NotFoundError("Analysis", analysis_id)
        return await self.repo.delete(analysis_id)

    def _parse_input(self, raw_input: str, input_type: str, command: str | None = None) -> dict:
        """Route to the appropriate parser."""
        parser_class = self.PARSER_MAP.get(input_type)
        if parser_class:
            return parser_class.parse(raw_input, command)
        return {"command": command, "parser": input_type, "data": {"raw_text": raw_input}, "issues": [], "warnings": []}

    @staticmethod
    def _generate_title(input_type: str, command: str | None, raw_input: str) -> str:
        """Generate a descriptive title for the analysis."""
        if command:
            return f"{input_type.title()} Analysis: {command}"
        first_line = raw_input.strip().split("\n")[0][:80]
        return f"{input_type.title()} Analysis: {first_line}"

    @staticmethod
    def _to_response(analysis) -> dict[str, Any]:
        """Convert an Analysis model to a response dict."""
        return {
            "id": analysis.id,
            "title": analysis.title,
            "description": analysis.description,
            "input_type": analysis.input_type,
            "input_command": analysis.input_command,
            "summary": analysis.summary,
            "root_cause": analysis.root_cause,
            "severity": analysis.severity,
            "confidence": analysis.confidence,
            "affected_devices": analysis.affected_devices or [],
            "recommended_commands": analysis.recommended_commands or [],
            "fix_steps": analysis.fix_steps or [],
            "verification_steps": analysis.verification_steps or [],
            "references": analysis.references or [],
            "security_implications": analysis.security_implications,
            "performance_implications": analysis.performance_implications,
            "status": analysis.status,
            "ai_model": analysis.ai_model,
            "tokens_used": analysis.tokens_used,
            "processing_time_ms": analysis.processing_time_ms,
            "is_favorite": analysis.is_favorite,
            "created_at": str(analysis.created_at),
            "updated_at": str(analysis.updated_at),
        }

    @staticmethod
    def _to_list_item(analysis) -> dict[str, Any]:
        return {
            "id": analysis.id,
            "title": analysis.title,
            "input_type": analysis.input_type,
            "severity": analysis.severity,
            "confidence": analysis.confidence,
            "status": analysis.status,
            "is_favorite": analysis.is_favorite,
            "created_at": str(analysis.created_at),
            "updated_at": str(analysis.updated_at),
        }
