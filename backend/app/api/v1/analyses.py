"""
NetMind AI — Analysis API Routes
"""

from fastapi import APIRouter, HTTPException, Query

from app.api.deps import AnalysisServiceDep, CurrentUser
from app.core.exceptions import NotFoundError
from app.schemas.analysis import AnalysisCreateRequest, ConfigDiffRequest

router = APIRouter(prefix="/analyses", tags=["Analyses"])


@router.post("", status_code=201)
async def create_analysis(
    data: AnalysisCreateRequest,
    user_id: CurrentUser,
    service: AnalysisServiceDep,
):
    """Submit text for AI-powered network analysis."""
    return await service.create_analysis(
        user_id=user_id,
        raw_input=data.raw_input,
        input_type=data.input_type,
        input_command=data.input_command,
        title=data.title,
    )


@router.get("")
async def list_analyses(
    user_id: CurrentUser,
    service: AnalysisServiceDep,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    severity: str | None = None,
    input_type: str | None = None,
    favorites: bool = False,
):
    """List analyses with pagination and filtering."""
    skip = (page - 1) * page_size
    return await service.list_analyses(
        user_id, skip=skip, limit=page_size,
        severity=severity, input_type=input_type,
        favorites_only=favorites,
    )


@router.get("/{analysis_id}")
async def get_analysis(
    analysis_id: str,
    user_id: CurrentUser,
    service: AnalysisServiceDep,
):
    """Get a specific analysis with full results."""
    try:
        return await service.get_analysis(analysis_id, user_id)
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.delete("/{analysis_id}")
async def delete_analysis(
    analysis_id: str,
    user_id: CurrentUser,
    service: AnalysisServiceDep,
):
    """Delete an analysis."""
    try:
        await service.delete_analysis(analysis_id, user_id)
        return {"success": True, "message": "Analysis deleted"}
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post("/{analysis_id}/favorite")
async def toggle_favorite(
    analysis_id: str,
    user_id: CurrentUser,
    service: AnalysisServiceDep,
):
    """Toggle favorite status on an analysis."""
    try:
        is_favorite = await service.toggle_favorite(analysis_id, user_id)
        return {"is_favorite": is_favorite}
    except NotFoundError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
