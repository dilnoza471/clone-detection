from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import time
import os
from pathlib import Path

from .models.schemas import DetectionRequest, DetectionResponse
from .agents.review_workflow import CodeReviewAgent

app = FastAPI(title="Code Clone Agent", version="1.0.0")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the agent
agent = CodeReviewAgent()

@app.get("/")
async def root():
    return {"message": "Code Clone Agent API", "status": "running"}

@app.post("/analyze", response_model=DetectionResponse)
async def analyze_code(request: DetectionRequest):
    """Analyze code for clones and generate review"""
    start_time = time.time()
    
    try:
        # Run the agent workflow
        result = agent.run(request.code, request.language)
        
        processing_time = time.time() - start_time
        
        return DetectionResponse(
            clones=result.get("clones", []),
            review=result.get("review"),
            processing_time=processing_time
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/detect-clones")
async def detect_clones_only(request: DetectionRequest):
    """Detect clones without review"""
    start_time = time.time()
    
    try:
        clones = agent.detector.detect_clones(
            request.code, 
            request.language,
            request.threshold
        )
        
        return {
            "clones": clones | [],
            "processing_time": time.time() - start_time
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/review")
async def review_only(request: DetectionRequest):
    """Review code without clone detection"""
    start_time = time.time()
    
    try:
        review = agent.reviewer.review_code(
            request.code,
            request.language
        )
        
        return {
            "review": review,
            "processing_time": time.time() - start_time
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Serve frontend if it exists
frontend_path = Path(__file__).parent.parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/ui", StaticFiles(directory=str(frontend_path), html=True), name="ui")