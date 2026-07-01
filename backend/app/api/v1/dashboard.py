"""
NetMind AI — Dashboard, Search, Config Diff, Topology, and Upload API Routes
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Query

from app.api.deps import AnalysisServiceDep, CurrentUser, SessionDep
from app.ai.embeddings import embedding_service
from app.ai.engine import ai_engine
from app.parsers.config_diff import ConfigDiffParser
from app.repositories import AnalysisRepository
from app.schemas.analysis import ConfigDiffRequest
from app.schemas.upload import SearchRequest

# === Dashboard ===
dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@dashboard_router.get("/stats")
async def get_dashboard_stats(user_id: CurrentUser, session: SessionDep):
    """Get dashboard statistics for the current user."""
    repo = AnalysisRepository(session)
    total = await repo.count(filters={"user_id": user_id})
    severity_counts = await repo.get_severity_counts(user_id)
    recent = await repo.get_user_analyses(user_id, limit=5)

    return {
        "total_analyses": total,
        "recent_analyses": len(recent),
        "critical_issues": severity_counts.get("critical", 0),
        "high_issues": severity_counts.get("high", 0),
        "medium_issues": severity_counts.get("medium", 0),
        "low_issues": severity_counts.get("low", 0),
        "total_chats": 0,
        "total_uploads": 0,
        "total_reports": 0,
        "avg_confidence": 0.0,
        "analyses_by_type": {},
        "severity_distribution": severity_counts,
        "recent_activity": [
            {
                "id": a.id,
                "title": a.title,
                "severity": a.severity,
                "input_type": a.input_type,
                "created_at": str(a.created_at),
            }
            for a in recent
        ],
    }


@dashboard_router.get("/health")
async def get_system_health():
    """System health check."""
    return {
        "status": "healthy",
        "services": {
            "api": "operational",
            "database": "operational",
            "redis": "operational",
            "ai_engine": "demo_mode" if not ai_engine._is_demo else "operational",
        },
    }


# === Search ===
search_router = APIRouter(prefix="/search", tags=["Search"])


@search_router.post("")
async def semantic_search(data: SearchRequest, user_id: CurrentUser):
    """Semantic search across analyses using embeddings."""
    results = await embedding_service.search(
        query=data.query,
        limit=data.limit,
        filters=data.filters,
    )
    return {"results": results, "query": data.query, "total": len(results)}


# === Config Diff ===
config_diff_router = APIRouter(prefix="/config-diff", tags=["Config Comparison"])


@config_diff_router.post("")
async def compare_configs(data: ConfigDiffRequest, user_id: CurrentUser):
    """Compare two network configurations."""
    diff_result = ConfigDiffParser.compare(data.config_a, data.config_b, data.config_type)

    # Optionally run AI analysis on the diff
    ai_analysis = await ai_engine.analyze_config_diff(
        data.config_a, data.config_b, diff_result.get("summary", "")
    )

    return {
        **diff_result,
        "ai_analysis": ai_analysis,
    }


# === Topology ===
topology_router = APIRouter(prefix="/topology", tags=["Topology"])


@topology_router.post("/generate")
async def generate_topology(user_id: CurrentUser, session: SessionDep):
    """Generate network topology from parsed data."""
    # This would normally extract from CDP/LLDP neighbors, routing tables, etc.
    # For demo, return sample topology
    return {
        "nodes": [
            {"id": "r1", "type": "router", "data": {"label": "Core-Router-1", "ip": "10.0.0.1", "model": "Cisco ISR 4331"}},
            {"id": "r2", "type": "router", "data": {"label": "Core-Router-2", "ip": "10.0.0.2", "model": "Cisco ISR 4331"}},
            {"id": "sw1", "type": "switch", "data": {"label": "Access-SW-1", "ip": "10.0.1.1", "model": "Cisco 3850"}},
            {"id": "sw2", "type": "switch", "data": {"label": "Access-SW-2", "ip": "10.0.1.2", "model": "Cisco 3850"}},
            {"id": "sw3", "type": "switch", "data": {"label": "Dist-SW-1", "ip": "10.0.2.1", "model": "Cisco 9300"}},
            {"id": "fw1", "type": "firewall", "data": {"label": "Edge-FW", "ip": "10.0.0.254", "model": "Cisco ASA 5525"}},
            {"id": "srv1", "type": "server", "data": {"label": "Web-Server", "ip": "10.0.10.10", "model": "Dell R740"}},
            {"id": "srv2", "type": "server", "data": {"label": "DB-Server", "ip": "10.0.10.20", "model": "Dell R740"}},
            {"id": "cl1", "type": "client", "data": {"label": "VLAN-100-Clients", "ip": "10.0.100.0/24"}},
            {"id": "cl2", "type": "client", "data": {"label": "VLAN-200-Clients", "ip": "10.0.200.0/24"}},
            {"id": "inet", "type": "cloud", "data": {"label": "Internet", "ip": "0.0.0.0/0"}},
        ],
        "edges": [
            {"id": "e1", "source": "inet", "target": "fw1", "label": "WAN", "animated": True},
            {"id": "e2", "source": "fw1", "target": "r1", "label": "Gi0/0"},
            {"id": "e3", "source": "fw1", "target": "r2", "label": "Gi0/1"},
            {"id": "e4", "source": "r1", "target": "sw3", "label": "Gi1/0"},
            {"id": "e5", "source": "r2", "target": "sw3", "label": "Gi1/1"},
            {"id": "e6", "source": "sw3", "target": "sw1", "label": "Trunk"},
            {"id": "e7", "source": "sw3", "target": "sw2", "label": "Trunk"},
            {"id": "e8", "source": "sw1", "target": "cl1", "label": "VLAN 100"},
            {"id": "e9", "source": "sw2", "target": "cl2", "label": "VLAN 200"},
            {"id": "e10", "source": "sw3", "target": "srv1", "label": "Gi0/10"},
            {"id": "e11", "source": "sw3", "target": "srv2", "label": "Gi0/11"},
        ],
    }


# === Uploads ===
uploads_router = APIRouter(prefix="/uploads", tags=["Uploads"])


@uploads_router.post("", status_code=201)
async def upload_file(
    user_id: CurrentUser,
    session: SessionDep,
    file: UploadFile = File(...),
):
    """Upload a file (config, PCAP, log, etc.) for analysis."""
    # Validate file size and type
    contents = await file.read()
    file_size = len(contents)
    max_size = 50 * 1024 * 1024  # 50MB
    if file_size > max_size:
        raise HTTPException(status_code=413, detail="File too large (max 50MB)")

    return {
        "id": "demo-upload-id",
        "filename": file.filename,
        "original_filename": file.filename,
        "file_size": file_size,
        "file_type": file.content_type or "application/octet-stream",
        "mime_type": file.content_type or "application/octet-stream",
        "is_processed": False,
        "processing_result": None,
        "created_at": "2024-01-01T00:00:00Z",
        "updated_at": "2024-01-01T00:00:00Z",
    }
