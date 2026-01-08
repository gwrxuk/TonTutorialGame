#!/usr/bin/env python3
"""
TON Tutorial Generator - FastAPI Application
Interactive REST API with Swagger UI for generating tutorials.
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from enum import Enum

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query, Path as PathParam
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from main import PlanParser, TutorialGenerator, TutorialTopic, Tutorial
from game_api import game_app

# =============================================================================
# Pydantic Models for API
# =============================================================================

class DifficultyLevel(str, Enum):
    beginner = "beginner"
    intermediate = "intermediate"
    advanced = "advanced"

class CategoryType(str, Enum):
    tutorial = "tutorial"
    how_to = "how-to"
    conceptual = "conceptual"
    reference = "reference"

class TopicResponse(BaseModel):
    """Response model for a single topic."""
    id: str = Field(..., description="Unique topic identifier")
    title: str = Field(..., description="Topic title")
    description: str = Field(..., description="Full topic description")
    category: str = Field(..., description="Topic category (tutorial, how-to, conceptual, reference)")
    difficulty: str = Field(..., description="Difficulty level")
    tags: List[str] = Field(default=[], description="Related tags")
    prerequisites: List[str] = Field(default=[], description="Required prerequisites")
    estimated_time: str = Field(..., description="Estimated completion time")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "topic-001",
                "title": "Own conceptual overviews, How-tos, References, and Tutorials",
                "description": "Own conceptual overviews, How-tos, References, and Tutorials for TON developers.",
                "category": "conceptual",
                "difficulty": "intermediate",
                "tags": ["documentation", "tutorials", "concepts"],
                "prerequisites": ["Basic understanding of TON blockchain"],
                "estimated_time": "30-60 minutes"
            }
        }

class TutorialResponse(BaseModel):
    """Response model for a generated tutorial."""
    topic_id: str
    title: str
    category: str
    difficulty: str
    content: str = Field(..., description="Generated markdown content")
    generated_at: str
    file_path: Optional[str] = None

class GenerationRequest(BaseModel):
    """Request model for generating tutorials."""
    topic_ids: Optional[List[str]] = Field(None, description="Specific topic IDs to generate. If empty, generates all.")
    categories: Optional[List[CategoryType]] = Field(None, description="Filter by categories")
    difficulties: Optional[List[DifficultyLevel]] = Field(None, description="Filter by difficulty levels")

class GenerationStatus(BaseModel):
    """Status of a generation job."""
    job_id: str
    status: str = Field(..., description="pending, running, completed, failed")
    total_topics: int
    generated_count: int
    started_at: str
    completed_at: Optional[str] = None
    results: Optional[List[str]] = None

class CustomTopicRequest(BaseModel):
    """Request to create a custom tutorial topic."""
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=1000)
    category: CategoryType = CategoryType.tutorial
    difficulty: DifficultyLevel = DifficultyLevel.intermediate
    tags: List[str] = Field(default=[])
    prerequisites: List[str] = Field(default=[])

class PlanUploadResponse(BaseModel):
    """Response after uploading a new plan."""
    message: str
    topics_count: int
    categories: dict

class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    timestamp: str

class StatsResponse(BaseModel):
    """Statistics response."""
    total_topics: int
    by_category: dict
    by_difficulty: dict
    total_generated: int

# =============================================================================
# Application Setup
# =============================================================================

app = FastAPI(
    title="🚀 TON Tutorial Generator API",
    description="""
## Interactive Tutorial Generation for TON Developers

This API automatically generates high-quality tutorials, how-to guides, 
conceptual overviews, and reference documentation based on your documentation plan.

### Features

- 📄 **Parse Plans**: Extract topics from your documentation plan
- ✨ **Generate Tutorials**: Create beautiful markdown tutorials
- 🎯 **Filter & Search**: Find topics by category, difficulty, or tags
- 📊 **Analytics**: Track generation statistics
- 🔄 **Async Generation**: Background processing for large batches

### Categories

| Category | Description |
|----------|-------------|
| `tutorial` | Step-by-step learning guides |
| `how-to` | Task-oriented procedures |
| `conceptual` | Explanatory overviews |
| `reference` | Technical specifications |

### Getting Started

1. Use `/topics` to see all available topics
2. Generate tutorials with `/generate`
3. Download results from `/tutorials`

Built with ❤️ for the TON Developer Community
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={
        "name": "TON Documentation Team",
        "url": "https://docs.ton.org",
    },
    license_info={
        "name": "MIT",
        "url": "https://opensource.org/licenses/MIT",
    },
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================================
# Global State
# =============================================================================

class AppState:
    def __init__(self):
        self.plan_path = Path(os.getenv("PLAN_PATH", "/app/input/tonplan.txt"))
        self.output_dir = Path(os.getenv("OUTPUT_DIR", "/app/output"))
        self.topics: List[TutorialTopic] = []
        self.generated_tutorials: dict = {}
        self.generation_jobs: dict = {}
        self.load_plan()
    
    def load_plan(self):
        """Load and parse the documentation plan."""
        if self.plan_path.exists():
            parser = PlanParser(str(self.plan_path))
            self.topics = parser.parse()

state = AppState()

# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def root():
    """Serve a beautiful landing page."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>TON Tutorial Generator</title>
        <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            :root {
                --ton-blue: #0088CC;
                --ton-dark: #1a1a2e;
                --ton-accent: #00D4AA;
                --gradient: linear-gradient(135deg, #0088CC 0%, #00D4AA 100%);
            }
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body {
                font-family: 'Space Grotesk', sans-serif;
                background: var(--ton-dark);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                color: #fff;
            }
            .container {
                text-align: center;
                padding: 2rem;
            }
            .logo {
                font-size: 4rem;
                margin-bottom: 1rem;
                animation: float 3s ease-in-out infinite;
            }
            @keyframes float {
                0%, 100% { transform: translateY(0); }
                50% { transform: translateY(-10px); }
            }
            h1 {
                font-size: 2.5rem;
                background: var(--gradient);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                margin-bottom: 0.5rem;
            }
            .subtitle {
                color: #888;
                font-size: 1.2rem;
                margin-bottom: 2rem;
            }
            .links {
                display: flex;
                gap: 1rem;
                justify-content: center;
                flex-wrap: wrap;
            }
            a {
                display: inline-flex;
                align-items: center;
                gap: 0.5rem;
                padding: 1rem 2rem;
                background: var(--gradient);
                color: #fff;
                text-decoration: none;
                border-radius: 12px;
                font-weight: 600;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            a:hover {
                transform: translateY(-2px);
                box-shadow: 0 10px 30px rgba(0, 136, 204, 0.3);
            }
            a.secondary {
                background: rgba(255,255,255,0.1);
                border: 1px solid rgba(255,255,255,0.2);
            }
            .stats {
                margin-top: 3rem;
                display: flex;
                gap: 2rem;
                justify-content: center;
            }
            .stat {
                text-align: center;
            }
            .stat-value {
                font-size: 2rem;
                font-weight: 700;
                color: var(--ton-accent);
            }
            .stat-label {
                color: #666;
                font-size: 0.9rem;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="logo">🚀</div>
            <h1>TON Tutorial Generator</h1>
            <p class="subtitle">Interactive API for generating TON developer tutorials</p>
            <div class="links">
                <a href="/docs">📚 Swagger UI</a>
                <a href="/redoc" class="secondary">📖 ReDoc</a>
                <a href="/topics" class="secondary">📋 View Topics</a>
            </div>
            <div class="stats">
                <div class="stat">
                    <div class="stat-value" id="topics">-</div>
                    <div class="stat-label">Topics</div>
                </div>
                <div class="stat">
                    <div class="stat-value" id="generated">-</div>
                    <div class="stat-label">Generated</div>
                </div>
            </div>
        </div>
        <script>
            fetch('/stats').then(r => r.json()).then(data => {
                document.getElementById('topics').textContent = data.total_topics;
                document.getElementById('generated').textContent = data.total_generated;
            });
        </script>
    </body>
    </html>
    """

@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check API health status."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.now().isoformat()
    )

@app.get("/stats", response_model=StatsResponse, tags=["System"])
async def get_stats():
    """Get generation statistics."""
    by_category = {}
    by_difficulty = {}
    
    for topic in state.topics:
        by_category[topic.category] = by_category.get(topic.category, 0) + 1
        by_difficulty[topic.difficulty] = by_difficulty.get(topic.difficulty, 0) + 1
    
    return StatsResponse(
        total_topics=len(state.topics),
        by_category=by_category,
        by_difficulty=by_difficulty,
        total_generated=len(state.generated_tutorials)
    )

# =============================================================================
# Topics Endpoints
# =============================================================================

@app.get("/topics", response_model=List[TopicResponse], tags=["Topics"])
async def list_topics(
    category: Optional[CategoryType] = Query(None, description="Filter by category"),
    difficulty: Optional[DifficultyLevel] = Query(None, description="Filter by difficulty"),
    search: Optional[str] = Query(None, description="Search in title and description"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Offset for pagination")
):
    """
    List all available topics from the documentation plan.
    
    Supports filtering by category, difficulty, and text search.
    """
    topics = state.topics
    
    # Apply filters
    if category:
        topics = [t for t in topics if t.category == category.value]
    
    if difficulty:
        topics = [t for t in topics if t.difficulty == difficulty.value]
    
    if search:
        search_lower = search.lower()
        topics = [t for t in topics if search_lower in t.title.lower() or search_lower in t.description.lower()]
    
    # Pagination
    topics = topics[offset:offset + limit]
    
    return [
        TopicResponse(
            id=t.id,
            title=t.title,
            description=t.description,
            category=t.category,
            difficulty=t.difficulty,
            tags=t.tags,
            prerequisites=t.prerequisites,
            estimated_time=t.estimated_time
        )
        for t in topics
    ]

@app.get("/topics/{topic_id}", response_model=TopicResponse, tags=["Topics"])
async def get_topic(topic_id: str = PathParam(..., description="Topic ID")):
    """Get a specific topic by ID."""
    for topic in state.topics:
        if topic.id == topic_id:
            return TopicResponse(
                id=topic.id,
                title=topic.title,
                description=topic.description,
                category=topic.category,
                difficulty=topic.difficulty,
                tags=topic.tags,
                prerequisites=topic.prerequisites,
                estimated_time=topic.estimated_time
            )
    
    raise HTTPException(status_code=404, detail=f"Topic {topic_id} not found")

@app.post("/topics", response_model=TopicResponse, tags=["Topics"])
async def create_custom_topic(request: CustomTopicRequest):
    """
    Create a custom tutorial topic.
    
    This allows you to add topics not in the original plan.
    """
    topic_id = f"custom-{len(state.topics) + 1:03d}"
    
    new_topic = TutorialTopic(
        id=topic_id,
        title=request.title,
        description=request.description,
        category=request.category.value,
        difficulty=request.difficulty.value,
        tags=request.tags or ["custom"],
        prerequisites=request.prerequisites or ["Basic understanding of TON blockchain"],
        estimated_time="30-60 minutes"
    )
    
    state.topics.append(new_topic)
    
    return TopicResponse(
        id=new_topic.id,
        title=new_topic.title,
        description=new_topic.description,
        category=new_topic.category,
        difficulty=new_topic.difficulty,
        tags=new_topic.tags,
        prerequisites=new_topic.prerequisites,
        estimated_time=new_topic.estimated_time
    )

# =============================================================================
# Generation Endpoints
# =============================================================================

@app.post("/generate/{topic_id}", response_model=TutorialResponse, tags=["Generation"])
async def generate_single_tutorial(topic_id: str = PathParam(..., description="Topic ID to generate")):
    """
    Generate a tutorial for a specific topic.
    
    Returns the generated markdown content immediately.
    """
    # Find the topic
    topic = None
    for t in state.topics:
        if t.id == topic_id:
            topic = t
            break
    
    if not topic:
        raise HTTPException(status_code=404, detail=f"Topic {topic_id} not found")
    
    # Generate the tutorial
    generator = TutorialGenerator()
    generator.output_dir = state.output_dir
    
    tutorial = generator.generate(topic)
    file_path = generator.save(tutorial)
    
    # Store in state
    state.generated_tutorials[topic_id] = {
        "tutorial": tutorial,
        "path": str(file_path)
    }
    
    return TutorialResponse(
        topic_id=topic.id,
        title=topic.title,
        category=topic.category,
        difficulty=topic.difficulty,
        content=tutorial.content,
        generated_at=tutorial.generated_at,
        file_path=str(file_path)
    )

@app.post("/generate", response_model=GenerationStatus, tags=["Generation"])
async def generate_batch(
    request: GenerationRequest,
    background_tasks: BackgroundTasks
):
    """
    Generate tutorials for multiple topics.
    
    This runs in the background for large batches.
    Returns a job ID to track progress.
    """
    import uuid
    
    job_id = str(uuid.uuid4())[:8]
    
    # Filter topics based on request
    topics_to_generate = state.topics
    
    if request.topic_ids:
        topics_to_generate = [t for t in topics_to_generate if t.id in request.topic_ids]
    
    if request.categories:
        cat_values = [c.value for c in request.categories]
        topics_to_generate = [t for t in topics_to_generate if t.category in cat_values]
    
    if request.difficulties:
        diff_values = [d.value for d in request.difficulties]
        topics_to_generate = [t for t in topics_to_generate if t.difficulty in diff_values]
    
    # Create job status
    state.generation_jobs[job_id] = {
        "status": "pending",
        "total": len(topics_to_generate),
        "generated": 0,
        "started_at": datetime.now().isoformat(),
        "completed_at": None,
        "results": []
    }
    
    # Run in background
    async def generate_all():
        job = state.generation_jobs[job_id]
        job["status"] = "running"
        
        generator = TutorialGenerator()
        generator.output_dir = state.output_dir
        
        for topic in topics_to_generate:
            try:
                tutorial = generator.generate(topic)
                file_path = generator.save(tutorial)
                state.generated_tutorials[topic.id] = {
                    "tutorial": tutorial,
                    "path": str(file_path)
                }
                job["results"].append(str(file_path))
                job["generated"] += 1
            except Exception as e:
                job["results"].append(f"ERROR: {topic.id} - {str(e)}")
        
        job["status"] = "completed"
        job["completed_at"] = datetime.now().isoformat()
    
    background_tasks.add_task(generate_all)
    
    return GenerationStatus(
        job_id=job_id,
        status="pending",
        total_topics=len(topics_to_generate),
        generated_count=0,
        started_at=datetime.now().isoformat()
    )

@app.get("/generate/status/{job_id}", response_model=GenerationStatus, tags=["Generation"])
async def get_generation_status(job_id: str):
    """Check the status of a batch generation job."""
    if job_id not in state.generation_jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    job = state.generation_jobs[job_id]
    
    return GenerationStatus(
        job_id=job_id,
        status=job["status"],
        total_topics=job["total"],
        generated_count=job["generated"],
        started_at=job["started_at"],
        completed_at=job.get("completed_at"),
        results=job.get("results")
    )

# =============================================================================
# Tutorial Retrieval Endpoints
# =============================================================================

@app.get("/tutorials", tags=["Tutorials"])
async def list_generated_tutorials():
    """List all generated tutorials."""
    return {
        "count": len(state.generated_tutorials),
        "tutorials": [
            {
                "topic_id": topic_id,
                "path": data["path"],
                "title": data["tutorial"].topic.title,
                "category": data["tutorial"].topic.category,
            }
            for topic_id, data in state.generated_tutorials.items()
        ]
    }

@app.get("/tutorials/{topic_id}", response_model=TutorialResponse, tags=["Tutorials"])
async def get_generated_tutorial(topic_id: str):
    """Get a previously generated tutorial."""
    if topic_id not in state.generated_tutorials:
        raise HTTPException(
            status_code=404, 
            detail=f"Tutorial for topic {topic_id} not found. Generate it first with POST /generate/{topic_id}"
        )
    
    data = state.generated_tutorials[topic_id]
    tutorial = data["tutorial"]
    
    return TutorialResponse(
        topic_id=tutorial.topic.id,
        title=tutorial.topic.title,
        category=tutorial.topic.category,
        difficulty=tutorial.topic.difficulty,
        content=tutorial.content,
        generated_at=tutorial.generated_at,
        file_path=data["path"]
    )

@app.get("/tutorials/{topic_id}/download", tags=["Tutorials"])
async def download_tutorial(topic_id: str):
    """Download a generated tutorial as a markdown file."""
    if topic_id not in state.generated_tutorials:
        raise HTTPException(status_code=404, detail=f"Tutorial for topic {topic_id} not found")
    
    file_path = Path(state.generated_tutorials[topic_id]["path"])
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Tutorial file not found on disk")
    
    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="text/markdown"
    )

# =============================================================================
# Plan Management Endpoints
# =============================================================================

@app.post("/plan/reload", response_model=PlanUploadResponse, tags=["Plan Management"])
async def reload_plan():
    """Reload the documentation plan from disk."""
    state.load_plan()
    
    by_category = {}
    for topic in state.topics:
        by_category[topic.category] = by_category.get(topic.category, 0) + 1
    
    return PlanUploadResponse(
        message="Plan reloaded successfully",
        topics_count=len(state.topics),
        categories=by_category
    )

@app.get("/plan/export", tags=["Plan Management"])
async def export_plan():
    """Export all topics as JSON."""
    return {
        "exported_at": datetime.now().isoformat(),
        "total_topics": len(state.topics),
        "topics": [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description,
                "category": t.category,
                "difficulty": t.difficulty,
                "tags": t.tags,
                "prerequisites": t.prerequisites,
                "estimated_time": t.estimated_time,
            }
            for t in state.topics
        ]
    }

# =============================================================================
# Interactive Preview Endpoints
# =============================================================================

@app.get("/preview/{topic_id}", response_class=HTMLResponse, tags=["Preview"])
async def preview_tutorial(topic_id: str):
    """
    Preview a generated tutorial as rendered HTML.
    
    Useful for reviewing tutorials before publishing.
    """
    if topic_id not in state.generated_tutorials:
        # Generate it first
        topic = None
        for t in state.topics:
            if t.id == topic_id:
                topic = t
                break
        
        if not topic:
            raise HTTPException(status_code=404, detail=f"Topic {topic_id} not found")
        
        generator = TutorialGenerator()
        generator.output_dir = state.output_dir
        tutorial = generator.generate(topic)
        file_path = generator.save(tutorial)
        state.generated_tutorials[topic_id] = {"tutorial": tutorial, "path": str(file_path)}
    
    tutorial = state.generated_tutorials[topic_id]["tutorial"]
    
    # Convert markdown to HTML (basic)
    import re
    content = tutorial.content
    
    # Basic markdown to HTML conversion
    content = re.sub(r'^# (.+)$', r'<h1>\1</h1>', content, flags=re.MULTILINE)
    content = re.sub(r'^## (.+)$', r'<h2>\1</h2>', content, flags=re.MULTILINE)
    content = re.sub(r'^### (.+)$', r'<h3>\1</h3>', content, flags=re.MULTILINE)
    content = re.sub(r'```(\w+)?\n(.*?)```', r'<pre><code class="\1">\2</code></pre>', content, flags=re.DOTALL)
    content = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', content)
    content = re.sub(r'\n\n', '</p><p>', content)
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{tutorial.topic.title}</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono&display=swap" rel="stylesheet">
        <style>
            :root {{ --accent: #0088CC; }}
            body {{ 
                font-family: 'Inter', sans-serif; 
                max-width: 800px; 
                margin: 0 auto; 
                padding: 2rem;
                background: #0d1117;
                color: #c9d1d9;
                line-height: 1.7;
            }}
            h1, h2, h3 {{ color: #fff; margin-top: 2rem; }}
            h1 {{ border-bottom: 2px solid var(--accent); padding-bottom: 0.5rem; }}
            pre {{ 
                background: #161b22; 
                padding: 1rem; 
                border-radius: 8px; 
                overflow-x: auto;
                border: 1px solid #30363d;
            }}
            code {{ font-family: 'JetBrains Mono', monospace; font-size: 0.9rem; }}
            a {{ color: var(--accent); }}
            table {{ width: 100%; border-collapse: collapse; margin: 1rem 0; }}
            th, td {{ border: 1px solid #30363d; padding: 0.75rem; text-align: left; }}
            th {{ background: #161b22; }}
            .back {{ 
                display: inline-block; 
                margin-bottom: 1rem; 
                color: var(--accent);
                text-decoration: none;
            }}
        </style>
    </head>
    <body>
        <a class="back" href="/docs">← Back to API Docs</a>
        <p>{content}</p>
    </body>
    </html>
    """


# Mount the game API
app.mount("/game", game_app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

