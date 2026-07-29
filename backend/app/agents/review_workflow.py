from typing import TypedDict, List, Dict
from langgraph.graph import StateGraph, END
from ..detectors.clone_detector import CloneDetector
from ..reviewers.llm_reviewer import LLMReviewer
from ..models.schemas import CloneResult, ReviewResult

class WorkflowState(TypedDict):
    code: str
    language: str
    clones: List[CloneResult]
    review: ReviewResult
    current_step: str
    error: str

class CodeReviewAgent:
    def __init__(self):
        self.detector = CloneDetector()
        self.reviewer = LLMReviewer()
        self.workflow = self._build_workflow()
    
    def _build_workflow(self):
        workflow = StateGraph(WorkflowState)
        
        # Define nodes
        workflow.add_node("detect_clones", self._detect_clones_node)
        workflow.add_node("analyze_clones", self._analyze_clones_node)
        workflow.add_node("review_code", self._review_code_node)
        workflow.add_node("generate_report", self._generate_report_node)
        
        # Define edges
        workflow.set_entry_point("detect_clones")
        workflow.add_edge("detect_clones", "analyze_clones")
        workflow.add_edge("analyze_clones", "review_code")
        workflow.add_edge("review_code", "generate_report")
        workflow.add_edge("generate_report", END)
        
        return workflow.compile()
    
    def _detect_clones_node(self, state: WorkflowState) -> WorkflowState:
        """Detect clones in the code"""
        try:
            clones = self.detector.detect_clones(
                state["code"], 
                state.get("language", "python")
            )
            state["clones"] = clones
            state["current_step"] = "clones_detected"
        except Exception as e:
            state["error"] = str(e)
            state["clones"] = []
        return state
    
    def _analyze_clones_node(self, state: WorkflowState) -> WorkflowState:
        """Analyze clone patterns"""
        # In production, this would do deeper analysis
        # For demo, just mark the step as complete
        state["current_step"] = "clones_analyzed"
        return state
    
    def _review_code_node(self, state: WorkflowState) -> WorkflowState:
        """Review the code using LLM"""
        try:
            review = self.reviewer.review_code(
                state["code"],
                state.get("language", "python")
            )
            state["review"] = review
            state["current_step"] = "review_completed"
        except Exception as e:
            state["error"] = str(e)
        return state
    
    def _generate_report_node(self, state: WorkflowState) -> WorkflowState:
        """Generate final report"""
        state["current_step"] = "report_generated"
        return state
    
    def run(self, code: str, language: str = "python") -> Dict:
        """Run the complete workflow"""
        initial_state = {
            "code": code,
            "language": language,
            "clones": [],
            "review": None,
            "current_step": "started",
            "error": ""
        }
        
        result = self.workflow.invoke(initial_state)
        
        return {
            "clones": result.get("clones", []),
            "review": result.get("review"),
            "status": "error" if result.get("error") else "success",
            "error": result.get("error", "")
        }