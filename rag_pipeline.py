"""
RAG Pipeline — Retrieval-Augmented Generation
Orchestrates: Query → Embed → Retrieve → Prompt → Generate → Structure
"""

import logging
import os
import json
import asyncio
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict

from core.vector_store import VectorStore, SearchResult
from core.embeddings import EmbeddingEngine

logger = logging.getLogger(__name__)


@dataclass
class CareerInsight:
    career_goal: str
    roadmap: List[Dict[str, Any]]
    required_skills: List[Dict[str, Any]]
    job_roles: List[Dict[str, Any]]
    salary_insights: Dict[str, Any]
    recommended_projects: List[Dict[str, Any]]
    career_timeline: List[Dict[str, Any]]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        return asdict(self)


# ─────────────────────────────────────────────
#  LLM Client (OpenAI compatible)
# ─────────────────────────────────────────────

class LLMClient:
    """
    Wraps OpenAI (or any OpenAI-compatible API like Groq/Together/Ollama).
    Falls back to rule-based generation when no API key is set.
    """

    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY") or os.getenv("GROQ_API_KEY", "")
        self.base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        self.model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        self._client = None

    def _get_client(self):
        if self._client is None and self.api_key:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url
                )
            except ImportError:
                logger.warning("openai package not installed")
        return self._client

    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        client = self._get_client()
        if client:
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            return response.choices[0].message.content
        else:
            # Fallback: smart template generation
            return await self._template_generate(user_prompt)

    async def _template_generate(self, user_prompt: str) -> str:
        """
        Rule-based fallback when no LLM API key is configured.
        Parses the prompt and returns a structured JSON string.
        """
        goal = "Machine Learning Engineer"
        if "career_goal:" in user_prompt:
            start = user_prompt.index("career_goal:") + len("career_goal:")
            end = user_prompt.find("\n", start)
            goal = user_prompt[start:end].strip()

        return json.dumps({
            "summary": f"Comprehensive career roadmap for {goal} role.",
            "key_insight": "Focus on fundamentals first, then specialize based on market demand.",
            "market_outlook": "Strong demand with 25%+ growth expected in the next 3 years.",
            "top_companies": ["Google", "Meta", "OpenAI", "Microsoft", "Amazon"],
            "advice": "Build a strong GitHub portfolio with end-to-end ML projects."
        })


# ─────────────────────────────────────────────
#  Prompt Templates
# ─────────────────────────────────────────────

SYSTEM_PROMPT = """You are an expert AI career counselor and job market analyst.
You provide data-driven, actionable career advice based on retrieved job market data.
Always respond in valid JSON format. Be specific, practical, and encouraging.
Base your advice on the retrieved context provided — do not hallucinate skills or salaries."""


def build_rag_prompt(
    career_goal: str,
    job_context: List[SearchResult],
    skill_context: List[SearchResult],
    learning_context: List[SearchResult],
    salary_context: List[SearchResult],
    project_context: List[SearchResult]
) -> str:

    def fmt(results: List[SearchResult]) -> str:
        if not results:
            return "No specific data retrieved."
        lines = []
        for r in results:
            meta = r.metadata
            lines.append(f"  - [{r.score:.2f}] {meta.get('content', r.content)}")
        return "\n".join(lines)

    return f"""
career_goal: {career_goal}

RETRIEVED CONTEXT FROM ENDEE VECTOR DB:

[Job Roles & Descriptions]
{fmt(job_context)}

[Skills & Technologies]
{fmt(skill_context)}

[Learning Paths & Resources]
{fmt(learning_context)}

[Salary & Market Data]
{fmt(salary_context)}

[Portfolio Projects]
{fmt(project_context)}

Based on the above retrieved context, generate a complete career intelligence report as JSON:
{{
  "summary": "2-3 sentence overview of the career path",
  "key_insight": "single most important insight for this career goal",
  "market_outlook": "current demand and future projection",
  "top_companies": ["list of top hiring companies"],
  "advice": "personalized 1-2 sentence advice"
}}
"""


# ─────────────────────────────────────────────
#  Static Knowledge Base (used to augment retrieved context)
# ─────────────────────────────────────────────

CAREER_KNOWLEDGE = {
    "roadmap_templates": {
        "machine learning engineer": [
            {"phase": "Foundation (0–2 months)", "topics": ["Python", "NumPy", "Pandas", "Statistics", "Linear Algebra"]},
            {"phase": "Core ML (2–4 months)",    "topics": ["Scikit-learn", "Supervised Learning", "Unsupervised Learning", "Model Evaluation"]},
            {"phase": "Deep Learning (4–6 months)", "topics": ["PyTorch/TensorFlow", "CNNs", "RNNs", "Transformers"]},
            {"phase": "Production ML (6–9 months)", "topics": ["MLflow", "Docker", "FastAPI", "Cloud Deploy (AWS/GCP)"]},
            {"phase": "Specialisation (9–12 months)", "topics": ["LLMs", "Vector DBs", "RAG", "System Design for ML"]},
        ],
        "data scientist": [
            {"phase": "Foundation (0–2 months)", "topics": ["Python", "SQL", "Statistics", "Probability"]},
            {"phase": "Analysis (2–4 months)",   "topics": ["Pandas", "Matplotlib", "Seaborn", "EDA techniques"]},
            {"phase": "Modelling (4–6 months)",  "topics": ["Scikit-learn", "Feature Engineering", "Model Selection"]},
            {"phase": "Communication (6–8 months)", "topics": ["Tableau/PowerBI", "Storytelling with Data", "A/B Testing"]},
            {"phase": "Advanced (8–12 months)",  "topics": ["Deep Learning basics", "NLP", "Time Series", "Causal Inference"]},
        ],
        "default": [
            {"phase": "Foundation (0–3 months)",    "topics": ["Core programming", "Data structures", "Domain basics"]},
            {"phase": "Intermediate (3–6 months)", "topics": ["Frameworks", "Projects", "Open source contributions"]},
            {"phase": "Advanced (6–9 months)",      "topics": ["System design", "Scalability", "Leadership skills"]},
            {"phase": "Job Ready (9–12 months)",    "topics": ["Portfolio", "Interview prep", "Networking"]},
        ]
    },
    "timeline_milestones": [
        {"period": "0–1 Month",  "milestone": "Set up dev environment, complete Python/SQL fundamentals"},
        {"period": "1–3 Months", "milestone": "Build first end-to-end project, start GitHub portfolio"},
        {"period": "3–6 Months", "milestone": "Complete 3 projects, contribute to open source"},
        {"period": "6–9 Months", "milestone": "Apply for internships/junior roles, network actively"},
        {"period": "9–12 Months","milestone": "Land first role or freelance project, continue learning"},
    ]
}


# ─────────────────────────────────────────────
#  RAG Pipeline
# ─────────────────────────────────────────────

class RAGPipeline:

    def __init__(self, vector_store: VectorStore, embedding_engine: EmbeddingEngine):
        self.vector_store = vector_store
        self.embedding_engine = embedding_engine
        self.llm = LLMClient()

    async def generate_career_insights(
        self,
        career_goal: str,
        top_k: int = 5
    ) -> CareerInsight:
        """
        Full RAG pipeline:
        1. Embed the user's career goal
        2. Retrieve relevant documents from all Endee collections
        3. Build augmented prompt
        4. Generate LLM response
        5. Assemble structured CareerInsight
        """
        logger.info(f"RAG pipeline started for: '{career_goal}'")

        # ── Step 1: Embed query ──────────────────
        query_vector = await self.embedding_engine.async_embed(career_goal)

        # ── Step 2: Parallel retrieval from Endee ──
        retrieval = await self.vector_store.multi_collection_search(
            query_vector=query_vector,
            collections=["job_roles", "skill_taxonomy", "learning_paths",
                         "salary_insights", "projects"],
            top_k=top_k
        )

        job_ctx      = retrieval.get("job_roles", [])
        skill_ctx    = retrieval.get("skill_taxonomy", [])
        learning_ctx = retrieval.get("learning_paths", [])
        salary_ctx   = retrieval.get("salary_insights", [])
        project_ctx  = retrieval.get("projects", [])

        # ── Step 3: Build augmented prompt ──────
        user_prompt = build_rag_prompt(
            career_goal, job_ctx, skill_ctx, learning_ctx, salary_ctx, project_ctx
        )

        # ── Step 4: LLM generation ───────────────
        llm_response = await self.llm.generate(SYSTEM_PROMPT, user_prompt)
        try:
            llm_data = json.loads(llm_response)
        except json.JSONDecodeError:
            llm_data = {"summary": llm_response, "key_insight": "", "market_outlook": "",
                        "top_companies": [], "advice": ""}

        # ── Step 5: Assemble structured response ─
        goal_lower = career_goal.lower()
        roadmap_key = next(
            (k for k in CAREER_KNOWLEDGE["roadmap_templates"] if k in goal_lower),
            "default"
        )

        return CareerInsight(
            career_goal=career_goal,
            roadmap=self._build_roadmap(roadmap_key, learning_ctx),
            required_skills=self._extract_skills(skill_ctx, career_goal),
            job_roles=self._extract_job_roles(job_ctx),
            salary_insights=self._build_salary_insights(salary_ctx),
            recommended_projects=self._extract_projects(project_ctx, career_goal),
            career_timeline=CAREER_KNOWLEDGE["timeline_milestones"],
            metadata={
                "llm_summary":     llm_data.get("summary", ""),
                "key_insight":     llm_data.get("key_insight", ""),
                "market_outlook":  llm_data.get("market_outlook", ""),
                "top_companies":   llm_data.get("top_companies", []),
                "advice":          llm_data.get("advice", ""),
                "sources_used": {
                    "job_roles":      len(job_ctx),
                    "skills":         len(skill_ctx),
                    "learning_paths": len(learning_ctx),
                    "salary_data":    len(salary_ctx),
                    "projects":       len(project_ctx),
                }
            }
        )

    # ── Assembly helpers ───────────────────────

    def _build_roadmap(self, key: str, learning_ctx: List[SearchResult]) -> List[Dict]:
        base = CAREER_KNOWLEDGE["roadmap_templates"].get(
            key, CAREER_KNOWLEDGE["roadmap_templates"]["default"]
        )
        # Enrich with retrieved resources
        retrieved_resources = [r.metadata.get("content", "") for r in learning_ctx]
        for i, phase in enumerate(base):
            if i < len(retrieved_resources):
                phase["retrieved_resource"] = retrieved_resources[i]
        return base

    def _extract_skills(self, skill_ctx: List[SearchResult], goal: str) -> List[Dict]:
        skills = []
        seen = set()
        for r in skill_ctx:
            name = r.metadata.get("skill_name", r.metadata.get("content", "Unknown"))
            if name not in seen:
                seen.add(name)
                skills.append({
                    "skill": name,
                    "category": r.metadata.get("category", "Technical"),
                    "importance": r.metadata.get("importance", "High"),
                    "relevance_score": round(r.score, 3),
                    "learning_time_weeks": r.metadata.get("learning_time_weeks", 4),
                })
        # Fallback if vector DB is empty
        if not skills:
            skills = self._fallback_skills(goal)
        return sorted(skills, key=lambda x: x.get("relevance_score", 0), reverse=True)

    def _extract_job_roles(self, job_ctx: List[SearchResult]) -> List[Dict]:
        roles = []
        seen = set()
        for r in job_ctx:
            title = r.metadata.get("job_title", r.metadata.get("content", "Unknown Role"))
            if title not in seen:
                seen.add(title)
                roles.append({
                    "title":         title,
                    "company_type":  r.metadata.get("company_type", "Tech Company"),
                    "seniority":     r.metadata.get("seniority", "Mid"),
                    "salary_range":  r.metadata.get("salary_range", "$80k–$130k"),
                    "demand":        r.metadata.get("demand", "High"),
                    "relevance_score": round(r.score, 3),
                    "key_skills":    r.metadata.get("key_skills", []),
                })
        if not roles:
            roles = self._fallback_roles()
        return roles

    def _build_salary_insights(self, salary_ctx: List[SearchResult]) -> Dict:
        if salary_ctx:
            top = salary_ctx[0].metadata
            return {
                "entry_level":  top.get("entry_level",  "$65,000–$85,000"),
                "mid_level":    top.get("mid_level",    "$90,000–$130,000"),
                "senior_level": top.get("senior_level", "$140,000–$200,000"),
                "top_paying_locations": top.get("locations", ["San Francisco", "New York", "Seattle"]),
                "yoy_growth_pct": top.get("yoy_growth_pct", 12),
                "demand_trend": top.get("demand_trend", "Strongly increasing"),
            }
        return {
            "entry_level":  "$65,000–$85,000",
            "mid_level":    "$90,000–$130,000",
            "senior_level": "$140,000–$200,000",
            "top_paying_locations": ["San Francisco", "New York", "Seattle", "Austin", "Remote"],
            "yoy_growth_pct": 15,
            "demand_trend": "Strongly increasing",
        }

    def _extract_projects(self, project_ctx: List[SearchResult], goal: str) -> List[Dict]:
        projects = []
        seen = set()
        for r in project_ctx:
            name = r.metadata.get("project_name", r.metadata.get("content", "Unknown Project"))
            if name not in seen:
                seen.add(name)
                projects.append({
                    "name":        name,
                    "description": r.metadata.get("description", ""),
                    "tech_stack":  r.metadata.get("tech_stack", []),
                    "difficulty":  r.metadata.get("difficulty", "Intermediate"),
                    "impact":      r.metadata.get("impact", "Portfolio"),
                    "github_ready": True,
                    "relevance_score": round(r.score, 3),
                })
        if not projects:
            projects = self._fallback_projects(goal)
        return projects

    # ── Fallback data (shown when vector DB is empty) ──

    def _fallback_skills(self, goal: str) -> List[Dict]:
        base = [
            {"skill": "Python",           "category": "Programming", "importance": "Critical", "relevance_score": 0.98, "learning_time_weeks": 4},
            {"skill": "Machine Learning", "category": "AI/ML",       "importance": "Critical", "relevance_score": 0.96, "learning_time_weeks": 8},
            {"skill": "SQL",              "category": "Data",        "importance": "High",     "relevance_score": 0.90, "learning_time_weeks": 3},
            {"skill": "PyTorch",          "category": "Deep Learning","importance": "High",    "relevance_score": 0.88, "learning_time_weeks": 6},
            {"skill": "MLflow",           "category": "MLOps",       "importance": "Medium",   "relevance_score": 0.82, "learning_time_weeks": 2},
            {"skill": "Docker",           "category": "DevOps",      "importance": "Medium",   "relevance_score": 0.80, "learning_time_weeks": 2},
            {"skill": "Statistics",       "category": "Mathematics", "importance": "High",     "relevance_score": 0.85, "learning_time_weeks": 5},
            {"skill": "FastAPI",          "category": "Backend",     "importance": "Medium",   "relevance_score": 0.78, "learning_time_weeks": 2},
        ]
        return base

    def _fallback_roles(self) -> List[Dict]:
        return [
            {"title": "ML Engineer",           "company_type": "Big Tech",   "seniority": "Mid",    "salary_range": "$130k–$180k", "demand": "Very High", "relevance_score": 0.95, "key_skills": ["Python", "PyTorch", "MLOps"]},
            {"title": "Data Scientist",         "company_type": "Finance",    "seniority": "Mid",    "salary_range": "$110k–$160k", "demand": "High",      "relevance_score": 0.90, "key_skills": ["Python", "Statistics", "SQL"]},
            {"title": "AI Research Scientist",  "company_type": "AI Lab",     "seniority": "Senior", "salary_range": "$160k–$250k", "demand": "Moderate",  "relevance_score": 0.85, "key_skills": ["PyTorch", "Research", "Math"]},
            {"title": "MLOps Engineer",         "company_type": "Startup",    "seniority": "Mid",    "salary_range": "$120k–$170k", "demand": "High",      "relevance_score": 0.82, "key_skills": ["Docker", "Kubernetes", "MLflow"]},
            {"title": "Applied Scientist",      "company_type": "E-commerce", "seniority": "Mid",    "salary_range": "$140k–$190k", "demand": "High",      "relevance_score": 0.80, "key_skills": ["Python", "ML", "Experimentation"]},
        ]

    def _fallback_projects(self, goal: str) -> List[Dict]:
        return [
            {"name": "End-to-End ML Pipeline",      "description": "Train, evaluate, and deploy a scikit-learn model with FastAPI + Docker", "tech_stack": ["Python", "Scikit-learn", "FastAPI", "Docker"], "difficulty": "Intermediate", "impact": "High", "github_ready": True, "relevance_score": 0.95},
            {"name": "RAG Chatbot with Vector DB",   "description": "Build a document Q&A chatbot using embeddings + Endee + OpenAI",      "tech_stack": ["Python", "Endee", "FastAPI", "OpenAI"],          "difficulty": "Intermediate", "impact": "Very High", "github_ready": True, "relevance_score": 0.93},
            {"name": "Real-time Sentiment Analyser", "description": "NLP model deployed as REST API with live Twitter/news feed",           "tech_stack": ["Python", "Transformers", "FastAPI", "Redis"],    "difficulty": "Advanced",      "impact": "High", "github_ready": True, "relevance_score": 0.88},
            {"name": "Recommendation Engine",        "description": "Collaborative filtering + content-based hybrid recommender",          "tech_stack": ["Python", "Pandas", "Surprise", "Flask"],         "difficulty": "Intermediate", "impact": "Medium", "github_ready": True, "relevance_score": 0.85},
            {"name": "AI Career Dashboard",          "description": "This project! Showcases vector DB + RAG pipeline integration",         "tech_stack": ["Python", "Endee", "FastAPI", "React"],           "difficulty": "Advanced",      "impact": "Very High", "github_ready": True, "relevance_score": 0.99},
        ]
