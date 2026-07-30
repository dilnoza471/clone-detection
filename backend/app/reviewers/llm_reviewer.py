import os
from typing import List
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
import json
import re
from ..models.schemas import ReviewResult, ReviewIssue

class LLMReviewer:
    def __init__(self):
        api_key = "AIzaSyAMEupeis5nqP53rtOiu0NvFi9iWo3RH3w"
        if not api_key:
            print("⚠️  No Google API key found. Running in mock mode.")
            self.mock_mode = True
        else:
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-pro", 
                    google_api_key=api_key,
                    temperature=0.3,
                    convert_system_message_to_human=True  # Important for Gemini
                )
                self.mock_mode = False
                print("✅ Google Gemini initialized successfully!")
            except Exception as e:
                print(f"⚠️  Failed to initialize Gemini: {e}")
                self.mock_mode = True
    
    def review_code(self, code: str, language: str = "python") -> ReviewResult:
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

        Return ONLY valid JSON with this exact structure (no other text, no markdown):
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
            # For Gemini, use invoke() instead of generate_content()
            response = self.llm.invoke(prompt)
            
            # Extract the text from the response
            response_text = response.content if hasattr(response, 'content') else str(response)
            
            # Clean the response - extract JSON from markdown if present
            response_text = self._extract_json(response_text)
            
            # Parse the JSON
            data = json.loads(response_text)
            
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

    def _extract_json(self, text: str) -> str:
        """Extract JSON from text that might contain markdown or extra text"""
        # Try to find JSON between ```json and ``` or just between ```
        json_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
        match = re.search(json_pattern, text, re.DOTALL)
        if match:
            return match.group(1)

        # Try to find a JSON object directly
        json_pattern = r'\{.*\}'
        match = re.search(json_pattern, text, re.DOTALL)
        if match:
            return match.group(0)

        return text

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

        if "import os" in code and "os.system" in code:
            issues.append(
                ReviewIssue(
                    severity="high",
                    category="security",
                    message="Using os.system is risky",
                    suggestion="Use subprocess module with proper argument handling"
                )
            )

        if "while True:" in code and "break" not in code:
            issues.append(
                ReviewIssue(
                    severity="high",
                    category="logic",
                    message="Potential infinite loop - no break condition found",
                    suggestion="Add a proper exit condition or break statement"
                )
            )

        if len(code.split('\n')) > 30:
            issues.append(
                ReviewIssue(
                    severity="medium",
                    category="maintainability",
                    message="Function is too long (more than 30 lines)",
                    suggestion="Break it into smaller, focused functions"
                )
            )

        # Check for unused imports (basic check)
        if "import " in code and "from " in code:
            issues.append(
                ReviewIssue(
                    severity="low",
                    category="style",
                    message="Check for unused imports",
                    suggestion="Remove unused imports to keep code clean"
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

        # Calculate score based on issues
        score = 100 - len(issues) * 10
        score = max(50, min(100, score))

        return ReviewResult(
            code=code,
            issues=issues,
            summary=f"Found {len(issues)} potential issues",
            overall_score=score
        )