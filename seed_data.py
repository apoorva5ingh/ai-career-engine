"""
Dataset Seeder
Loads the career intelligence dataset into Endee vector collections.
Run once: python scripts/seed_data.py

This demonstrates:
- Loading structured JSON/CSV data
- Generating embeddings via EmbeddingEngine
- Upserting into Endee vector collections
"""

import asyncio
import sys
import os
import json
import logging

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from core.vector_store import VectorStore
from core.embeddings import EmbeddingEngine

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
#  Dataset Definitions
# ─────────────────────────────────────────────

JOB_ROLES = [
    {"id": "job_001", "job_title": "Machine Learning Engineer",      "company_type": "Big Tech",    "seniority": "Mid",    "salary_range": "$130k–$180k", "demand": "Very High", "yoe": "2–5", "key_skills": ["Python", "PyTorch", "MLOps", "Distributed Systems"],      "content": "Machine Learning Engineer designs and deploys production ML models at scale using Python, PyTorch, and MLOps practices"},
    {"id": "job_002", "job_title": "Data Scientist",                  "company_type": "Finance",     "seniority": "Mid",    "salary_range": "$110k–$155k", "demand": "High",      "yoe": "2–4", "key_skills": ["Python", "Statistics", "SQL", "Tableau"],                   "content": "Data Scientist extracts insights from large datasets using statistical modeling and machine learning to drive business decisions"},
    {"id": "job_003", "job_title": "AI Research Scientist",           "company_type": "AI Lab",      "seniority": "Senior", "salary_range": "$160k–$250k", "demand": "Moderate",  "yoe": "5+",  "key_skills": ["PyTorch", "Research", "Linear Algebra", "Paper Writing"],  "content": "AI Research Scientist advances the frontier of machine learning through novel research, experiments, and published papers"},
    {"id": "job_004", "job_title": "MLOps Engineer",                  "company_type": "Startup",     "seniority": "Mid",    "salary_range": "$120k–$165k", "demand": "High",      "yoe": "2–4", "key_skills": ["Docker", "Kubernetes", "MLflow", "CI/CD"],                 "content": "MLOps Engineer builds infrastructure to reliably train, deploy, monitor, and retrain ML models in production environments"},
    {"id": "job_005", "job_title": "NLP Engineer",                    "company_type": "Enterprise",  "seniority": "Mid",    "salary_range": "$125k–$175k", "demand": "High",      "yoe": "2–5", "key_skills": ["Transformers", "HuggingFace", "spaCy", "LLMs"],            "content": "NLP Engineer builds language-based AI products using transformers, LLMs, and fine-tuning techniques"},
    {"id": "job_006", "job_title": "Computer Vision Engineer",        "company_type": "Robotics",    "seniority": "Mid",    "salary_range": "$130k–$180k", "demand": "High",      "yoe": "3–5", "key_skills": ["OpenCV", "CNNs", "YOLO", "PyTorch"],                       "content": "Computer Vision Engineer develops systems that interpret visual data using deep learning and image processing"},
    {"id": "job_007", "job_title": "Applied Scientist",               "company_type": "E-commerce",  "seniority": "Senior", "salary_range": "$150k–$210k", "demand": "High",      "yoe": "4–7", "key_skills": ["Python", "Experimentation", "ML", "Product Sense"],       "content": "Applied Scientist bridges research and product by running ML experiments that directly impact user-facing features"},
    {"id": "job_008", "job_title": "Data Engineer",                   "company_type": "Any",         "seniority": "Mid",    "salary_range": "$115k–$160k", "demand": "Very High", "yoe": "2–5", "key_skills": ["Spark", "Airflow", "SQL", "Python", "dbt"],                "content": "Data Engineer builds scalable pipelines that collect, clean, and serve data for analytics and ML teams"},
    {"id": "job_009", "job_title": "Generative AI Engineer",          "company_type": "AI Startup",  "seniority": "Mid",    "salary_range": "$140k–$200k", "demand": "Very High", "yoe": "1–4", "key_skills": ["LLMs", "RAG", "Vector DBs", "Prompt Engineering"],        "content": "Generative AI Engineer builds applications powered by LLMs using RAG, vector databases, and prompt engineering"},
    {"id": "job_010", "job_title": "Junior ML Engineer",              "company_type": "Startup",     "seniority": "Junior", "salary_range": "$75k–$110k",  "demand": "High",      "yoe": "0–2", "key_skills": ["Python", "Scikit-learn", "Git", "Pandas"],                "content": "Junior ML Engineer assists in building and evaluating machine learning models under senior guidance"},
]

SKILLS = [
    {"id": "skill_001", "skill_name": "Python",              "category": "Programming",  "importance": "Critical", "learning_time_weeks": 4,  "content": "Python programming for data science and ML, including NumPy, Pandas, and OOP"},
    {"id": "skill_002", "skill_name": "PyTorch",             "category": "Deep Learning","importance": "Critical", "learning_time_weeks": 6,  "content": "PyTorch deep learning framework for building and training neural networks"},
    {"id": "skill_003", "skill_name": "TensorFlow/Keras",    "category": "Deep Learning","importance": "High",     "learning_time_weeks": 6,  "content": "TensorFlow and Keras for production ML model development and deployment"},
    {"id": "skill_004", "skill_name": "Scikit-learn",        "category": "ML",           "importance": "Critical", "learning_time_weeks": 4,  "content": "Scikit-learn for classical machine learning algorithms and pipelines"},
    {"id": "skill_005", "skill_name": "SQL",                 "category": "Data",         "importance": "High",     "learning_time_weeks": 3,  "content": "SQL for querying, transforming, and analyzing structured data in relational databases"},
    {"id": "skill_006", "skill_name": "Statistics & Probability","category": "Mathematics","importance": "High",   "learning_time_weeks": 5,  "content": "Statistical concepts including hypothesis testing, distributions, and Bayesian thinking for ML"},
    {"id": "skill_007", "skill_name": "Docker",              "category": "DevOps",       "importance": "High",     "learning_time_weeks": 2,  "content": "Docker containerisation for packaging and deploying ML models consistently across environments"},
    {"id": "skill_008", "skill_name": "MLflow",              "category": "MLOps",        "importance": "Medium",   "learning_time_weeks": 2,  "content": "MLflow for experiment tracking, model registry, and ML lifecycle management"},
    {"id": "skill_009", "skill_name": "FastAPI",             "category": "Backend",      "importance": "Medium",   "learning_time_weeks": 2,  "content": "FastAPI for building high-performance REST APIs to serve ML models in production"},
    {"id": "skill_010", "skill_name": "Transformers/HuggingFace","category": "NLP",      "importance": "High",     "learning_time_weeks": 5,  "content": "HuggingFace Transformers library for NLP, text classification, and LLM fine-tuning"},
    {"id": "skill_011", "skill_name": "Vector Databases",    "category": "AI Infra",     "importance": "High",     "learning_time_weeks": 2,  "content": "Vector databases like Endee, Pinecone, and Weaviate for semantic search and RAG systems"},
    {"id": "skill_012", "skill_name": "LangChain / LlamaIndex","category": "AI Infra",   "importance": "Medium",   "learning_time_weeks": 3,  "content": "LLM orchestration frameworks for building RAG pipelines and agentic AI applications"},
    {"id": "skill_013", "skill_name": "Cloud Platforms (AWS/GCP)","category": "Cloud",   "importance": "High",     "learning_time_weeks": 4,  "content": "Cloud deployment of ML models using SageMaker, Vertex AI, or equivalent managed services"},
    {"id": "skill_014", "skill_name": "Git & GitHub",        "category": "Tools",        "importance": "Critical", "learning_time_weeks": 1,  "content": "Version control and collaboration using Git; maintaining a strong GitHub portfolio"},
    {"id": "skill_015", "skill_name": "Linear Algebra",      "category": "Mathematics",  "importance": "High",     "learning_time_weeks": 4,  "content": "Linear algebra concepts (matrices, eigenvalues, SVD) essential for understanding ML algorithms"},
]

LEARNING_PATHS = [
    {"id": "lp_001", "content": "Fast.ai Practical Deep Learning course — best hands-on intro to modern deep learning, free online",         "type": "Course",   "duration_weeks": 7,  "free": True,  "url": "https://course.fast.ai"},
    {"id": "lp_002", "content": "Andrew Ng Machine Learning Specialization on Coursera — gold standard ML fundamentals with certificates", "type": "Course",   "duration_weeks": 10, "free": False, "url": "https://coursera.org/specializations/machine-learning-introduction"},
    {"id": "lp_003", "content": "Andrej Karpathy Neural Networks Zero to Hero YouTube series — best free resource for deep learning from scratch","type":"Video","duration_weeks": 5, "free": True,  "url": "https://youtube.com/@andrejkarpathy"},
    {"id": "lp_004", "content": "Hands-On ML with Scikit-Learn, Keras, and TensorFlow by Aurélien Géron — definitive ML engineering book", "type": "Book",    "duration_weeks": 12, "free": False, "url": "https://oreilly.com/library/view/hands-on-machine-learning"},
    {"id": "lp_005", "content": "CS231n Stanford Computer Vision course notes — comprehensive CNNs and vision fundamentals, free online",    "type": "Course",   "duration_weeks": 8,  "free": True,  "url": "https://cs231n.stanford.edu"},
    {"id": "lp_006", "content": "LangChain documentation and cookbook — practical RAG pipeline and LLM agent development tutorials",         "type": "Docs",     "duration_weeks": 2,  "free": True,  "url": "https://docs.langchain.com"},
    {"id": "lp_007", "content": "Kaggle competitions and datasets — best platform for applied ML practice with real-world problems",          "type": "Practice", "duration_weeks": 0,  "free": True,  "url": "https://kaggle.com"},
    {"id": "lp_008", "content": "Full Stack Deep Learning course — covers MLOps, deployment, and production ML best practices",               "type": "Course",   "duration_weeks": 6,  "free": True,  "url": "https://fullstackdeeplearning.com"},
    {"id": "lp_009", "content": "StatQuest with Josh Starmer YouTube channel — excellent intuitive explanations of statistics and ML",         "type": "Video",    "duration_weeks": 0,  "free": True,  "url": "https://youtube.com/@statquest"},
    {"id": "lp_010", "content": "MLOps Zoomcamp by DataTalks.Club — free cohort-based MLOps course with hands-on projects",                  "type": "Course",   "duration_weeks": 9,  "free": True,  "url": "https://github.com/DataTalksClub/mlops-zoomcamp"},
]

SALARY_DATA = [
    {"id": "sal_001", "role_category": "ML / AI Engineering", "entry_level": "$75,000–$100,000", "mid_level": "$120,000–$160,000", "senior_level": "$160,000–$250,000", "yoy_growth_pct": 18, "demand_trend": "Strongly increasing", "top_locations": ["San Francisco", "Seattle", "New York", "Remote"], "content": "ML Engineer salary data 2024: strong compensation growth driven by LLM boom and shortage of qualified engineers"},
    {"id": "sal_002", "role_category": "Data Science",         "entry_level": "$65,000–$90,000",  "mid_level": "$100,000–$140,000", "senior_level": "$145,000–$200,000", "yoy_growth_pct": 12, "demand_trend": "Increasing",          "top_locations": ["New York", "Chicago", "Austin", "Remote"],          "content": "Data Scientist salary data 2024: steady demand with finance and healthcare sectors paying premium"},
    {"id": "sal_003", "role_category": "MLOps / AI Infra",     "entry_level": "$80,000–$105,000", "mid_level": "$125,000–$170,000", "senior_level": "$170,000–$230,000", "yoy_growth_pct": 22, "demand_trend": "Rapidly increasing",   "top_locations": ["San Francisco", "Seattle", "Boston", "Remote"],     "content": "MLOps Engineer salary data 2024: highest growth segment as companies rush to productionise AI systems"},
    {"id": "sal_004", "role_category": "Generative AI",        "entry_level": "$90,000–$120,000", "mid_level": "$140,000–$200,000", "senior_level": "$200,000–$350,000", "yoy_growth_pct": 35, "demand_trend": "Explosive growth",     "top_locations": ["San Francisco", "New York", "London", "Remote"],    "content": "Generative AI Engineer salary data 2024: hottest category with massive demand and compensation packages"},
    {"id": "sal_005", "role_category": "Data Engineering",     "entry_level": "$70,000–$95,000",  "mid_level": "$110,000–$150,000", "senior_level": "$150,000–$205,000", "yoy_growth_pct": 15, "demand_trend": "Increasing",          "top_locations": ["Seattle", "New York", "Austin", "Remote"],          "content": "Data Engineer salary data 2024: strong baseline demand as every company needs data infrastructure"},
]

PROJECTS = [
    {"id": "proj_001", "project_name": "End-to-End ML Pipeline",           "description": "Train a classification model, evaluate it, wrap in FastAPI, containerise with Docker, deploy to cloud. Covers the full production ML lifecycle.",                           "tech_stack": ["Python", "Scikit-learn", "FastAPI", "Docker", "GitHub Actions"],         "difficulty": "Intermediate", "impact": "High",      "estimated_days": 5,  "content": "Build a production ML pipeline: data preprocessing, model training, FastAPI serving, Docker deployment with CI/CD"},
    {"id": "proj_002", "project_name": "RAG Document Intelligence System",  "description": "Upload PDFs, generate embeddings, store in Endee, build a Q&A chatbot. Demonstrates real-world RAG architecture used at companies like Notion and Glean.",              "tech_stack": ["Python", "Endee", "OpenAI/Groq", "FastAPI", "React"],                    "difficulty": "Intermediate", "impact": "Very High", "estimated_days": 7,  "content": "RAG chatbot: PDF ingestion, embedding generation, Endee vector storage, semantic retrieval, LLM answer generation"},
    {"id": "proj_003", "project_name": "Real-time Sentiment Analyser API",  "description": "Fine-tune a BERT model for sentiment analysis on financial news. Serve via REST API with Redis caching. Shows NLP + production skills.",                              "tech_stack": ["Python", "Transformers", "FastAPI", "Redis", "Docker"],                  "difficulty": "Advanced",     "impact": "High",      "estimated_days": 6,  "content": "NLP sentiment analysis: HuggingFace fine-tuning, FastAPI inference endpoint, Redis caching, Docker deployment"},
    {"id": "proj_004", "project_name": "AI-Powered Job Recommender",        "description": "Scrape job listings, embed them, store in vector DB, build semantic job search. Directly showcases skills relevant to Endee use cases.",                                "tech_stack": ["Python", "Endee", "Sentence-Transformers", "FastAPI", "React"],          "difficulty": "Intermediate", "impact": "Very High", "estimated_days": 8,  "content": "Semantic job recommender: web scraping, embedding, Endee storage, similarity search, personalised ranking"},
    {"id": "proj_005", "project_name": "MLOps Dashboard with Experiment Tracking","description": "Build an MLflow experiment tracker with Streamlit UI showing live metrics, model comparisons, and artifact management.",                                          "tech_stack": ["Python", "MLflow", "Streamlit", "Scikit-learn", "Docker"],               "difficulty": "Intermediate", "impact": "Medium",    "estimated_days": 4,  "content": "MLOps experiment tracker: MLflow runs, metric logging, model comparison dashboard, artifact storage"},
    {"id": "proj_006", "project_name": "Multimodal Image + Text Search",    "description": "Use CLIP embeddings to build a search engine that accepts both image and text queries. Stores embeddings in Endee.",                                                   "tech_stack": ["Python", "CLIP", "Endee", "FastAPI", "React"],                           "difficulty": "Advanced",     "impact": "Very High", "estimated_days": 10, "content": "Multimodal search: CLIP image-text embeddings, Endee vector storage, cross-modal retrieval, React search UI"},
]


# ─────────────────────────────────────────────
#  Seeder
# ─────────────────────────────────────────────

async def seed():
    logger.info("=" * 60)
    logger.info("  AI Career Engine — Dataset Seeder")
    logger.info("=" * 60)

    # Init services
    vector_store = VectorStore()
    await vector_store.initialize()

    embedding_engine = EmbeddingEngine()

    datasets = [
        ("job_roles",       JOB_ROLES,       "job_title"),
        ("skill_taxonomy",  SKILLS,          "skill_name"),
        ("learning_paths",  LEARNING_PATHS,  "content"),
        ("salary_insights", SALARY_DATA,     "role_category"),
        ("projects",        PROJECTS,        "project_name"),
    ]

    total_vectors = 0

    for collection, records, primary_field in datasets:
        logger.info(f"\n📦 Seeding '{collection}' ({len(records)} records)...")

        # Generate embeddings for the primary text field
        texts = [r["content"] for r in records]
        vectors_list = embedding_engine.embed_batch(texts)

        # Build vector payload
        vectors = []
        for record, vector in zip(records, vectors_list):
            vectors.append({
                "id":       record["id"],
                "values":   vector,
                "metadata": record
            })

        result = await vector_store.upsert_vectors(collection, vectors)
        logger.info(f"  ✅ Upserted {result['upserted']} vectors")
        total_vectors += result["upserted"]

    logger.info(f"\n{'='*60}")
    logger.info(f"  ✅ Seeding complete! Total vectors stored: {total_vectors}")
    logger.info(f"{'='*60}")

    # Show stats
    stats = await vector_store.get_stats()
    for col, info in stats.items():
        logger.info(f"  {col}: {info}")


if __name__ == "__main__":
    asyncio.run(seed())
