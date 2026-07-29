import os
from typing import List
from openai import OpenAI
import json
from ..models.schemas import ReviewResult, ReviewIssue

class LLMReviewer:
    def __init__(self):
        # Initialize OpenAI client (or use OpenRouter for more model options)
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            # Fallback to a mock reviewer for demo without API key
            self.mock_mode = True
        else:
            self.client = OpenAI(api_key=api_key)
            self.mock_mode = False
    
    def review_code(self, code: str, language: str = "python") -> ReviewResult:
        """Review code for issues and provide feedback"""
        
        if self.mock_mode:
            return self._mock_review(code)
        
        prompt = f"""
        You are an expert code reviewer. Review the following {language} code for:
        1. Security vulnerabilities (critical)
        2. Performance issues (high)
        3. Logic bugs (critical)
        4. Code style and maintainability (medium)
        5. Best practices violations
        
        Code:
        {code}
        Return your review in JSON format with this structure:
        {{
            "issues": [
                {{
                    "severity": "critical|high|medium|low|info",
                    "category": "security|performance|logic|style|maintainability",
                    "message": "Description of the issue",
                    "line_numbers": [line numbers if applicable],
                    "suggestion": "How to fix it"
                }}
            ],
            "summary": "Brief summary of the review",
            "overall_score": 0-100
        }}
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are an expert code reviewer. Output valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            data = json.loads(response.choices[0].message.content)
            
            # Convert to ReviewResult model
            issues = [
                ReviewIssue(
                    severity=issue.get("severity", "info"),
                    category=issue.get("category", "style"),
                    message=issue.get("message", ""),
                    line_numbers=issue.get("line_numbers"),
                    suggestion=issue.get("suggestion")
                )
                for issue in data.get("issues", [])
            ]
            
            return ReviewResult(
                code=code,
                issues=issues,
                summary=data.get("summary", "Code review completed."),
                overall_score=data.get("overall_score", 70)
            )
            
        except Exception as e:
            print(f"LLM review failed: {e}")
            return self._mock_review(code)

    def _mock_review(self, code: str) -> ReviewResult:
        """Mock review for demo without API key"""
        issues = []

        # Check for common issues (basic pattern matching)
        if "print" in code and "return" not in code:
            issues.append(
                ReviewIssue(
                    severity="low",
                    category="style",
                    message="Debug print statements found in production code",
                    suggestion="Remove print statements or use proper logging"
                )
            )

        if "eval(" in code or "exec(" in code:
            issues.append(
                ReviewIssue(
                    severity="critical",
                    category="security",
                    message="Use of eval/exec is dangerous",
                    suggestion="Avoid dynamic code execution"
                )
            )

        if len(code.split('\n')) > 50:
            issues.append(
                ReviewIssue(
                    severity="medium",
                    category="maintainability",
                    message="Function is too long",
                    suggestion="Break it into smaller functions"
                )
            )

        if not issues:
            issues.append(
                ReviewIssue(
                    severity="info",
                    category="style",
                    message="Code looks clean",
                    suggestion="No major issues detected"
                )
            )

        score = 100 - len(issues) * 10
        score = max(50, min(100, score))

        return ReviewResult(
            code=code,
            issues=issues,
            summary=f"Found {len(issues)} potential issues",
            overall_score=score
        )