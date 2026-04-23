"""
Career Intelligence API Routes
All endpoints follow RESTful conventions with proper validation and error handling
"""

from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, Field, validator
from typing import Optional, List
import logging
import time

logger = logging.getLogger(__name__)

router = APIRouter()


# ── Request / Response Models ──────────────────

class CareerQueryRequest(BaseModel):
    career_goal: str = Field(
        ...,
        min_length=5,
        max_length=200,
        example="I want to become a Machine Learning Engineer",
        description="The career goal or role the user is targeting"
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of documents to retrieve per collection"
    )

    @validator("career_goal")
    def clean_goal(cls, v):
        return v.strip()


class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=500)
    collection: str = Field(default="job_roles")
    top_k: int = Field(default=5, ge=1, le=20)


class IngestRequest(BaseModel):
    collection: str
    documents: List[dict]


# ── Endpoints ──────────────────────────────────

@router.post("/career/analyze", summary="Generate full career intelligence report")
async def analyze_career(request: Request, body: CareerQueryRequest):
    """
    Main RAG endpoint. Takes a career goal and returns:
    - Step-by-step roadmap
    - Required skills (ranked)
    - Real job roles
    - Salary trends
    - Recommended projects
    - Career timeline
    """
    start = time.time()

    try:
        rag: object = request.app.state.rag_pipeline
        insight = await rag.generate_career_insights(
            career_goal=body.career_goal,
            top_k=body.top_k
        )
        elapsed = round(time.time() - start, 3)
        logger.info(f"Career analysis for '{body.career_goal}' completed in {elapsed}s")

        return {
            "success": True,
            "elapsed_seconds": elapsed,
            "data": insight.to_dict()
        }

    except Exception as e:
        logger.error(f"Career analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/search/semantic", summary="Direct semantic search in a vector collection")
async def semantic_search(request: Request, body: SemanticSearchRequest):
    """
    Raw semantic search against any Endee collection.
    Useful for debugging and exploring what's stored.
    """
    try:
        embedding_engine = request.app.state.embedding_engine
        vector_store = request.app.state.vector_store

        query_vector = await embedding_engine.async_embed(body.query)
        results = await vector_store.semantic_search(
            collection=body.collection,
            query_vector=query_vector,
            top_k=body.top_k
        )

        return {
            "success": True,
            "query": body.query,
            "collection": body.collection,
            "results": [
                {
                    "id":       r.id,
                    "score":    round(r.score, 4),
                    "content":  r.content,
                    "metadata": r.metadata
                }
                for r in results
            ]
        }

    except Exception as e:
        logger.error(f"Semantic search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/career/skills", summary="Get skills for a career role")
async def get_skills(
    request: Request,
    role: str = Query(..., description="Job role to look up skills for"),
    top_k: int = Query(default=10, ge=1, le=30)
):
    """Lightweight endpoint to get ranked skills for a specific role."""
    try:
        embedding_engine = request.app.state.embedding_engine
        vector_store = request.app.state.vector_store

        query_vector = await embedding_engine.async_embed(f"skills required for {role}")
        results = await vector_store.semantic_search(
            collection="skill_taxonomy",
            query_vector=query_vector,
            top_k=top_k
        )

        skills = [
            {
                "skill":    r.metadata.get("skill_name", r.content),
                "category": r.metadata.get("category", "Technical"),
                "score":    round(r.score, 4)
            }
            for r in results
        ]

        return {"success": True, "role": role, "skills": skills}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/career/jobs", summary="Get job roles matching a career goal")
async def get_jobs(
    request: Request,
    goal: str = Query(..., description="Career goal"),
    top_k: int = Query(default=8, ge=1, le=20)
):
    """Fetch semantically relevant job roles from Endee."""
    try:
        embedding_engine = request.app.state.embedding_engine
        vector_store = request.app.state.vector_store

        query_vector = await embedding_engine.async_embed(goal)
        results = await vector_store.semantic_search("job_roles", query_vector, top_k)

        jobs = [
            {
                "title":        r.metadata.get("job_title", r.content),
                "salary_range": r.metadata.get("salary_range", "N/A"),
                "demand":       r.metadata.get("demand", "Unknown"),
                "key_skills":   r.metadata.get("key_skills", []),
                "score":        round(r.score, 4)
            }
            for r in results
        ]

        return {"success": True, "goal": goal, "jobs": jobs}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", summary="Get vector DB collection statistics")
async def get_stats(request: Request):
    """Returns document counts for all Endee collections."""
    try:
        stats = await request.app.state.vector_store.get_stats()
        embed_stats = request.app.state.embedding_engine.cache_stats
        return {
            "success": True,
            "vector_db_stats": stats,
            "embedding_cache": embed_stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
