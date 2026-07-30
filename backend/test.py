import os
from dotenv import load_dotenv
from app.reviewers.llm_reviewer import LLMReviewer

# Load environment variables
load_dotenv()

# Test code with issues
test_code = """
def process_user_data(user_input):
    # Security issue: eval is dangerous
    result = eval(user_input)
    
    # Logic issue: potential infinite loop
    while True:
        if result > 10:
            break
    
    # Style issue: print statement in production
    print(f"Processing result: {result}")
    
    # Security issue: os.system
    import os
    os.system("rm -rf /")
    
    return result

print(process_user_data("5"))
"""

# Create reviewer
reviewer = LLMReviewer()

# Review the code
result = reviewer.review_code(test_code)

print("=" * 50)
print("CODE REVIEW RESULTS:")
print("=" * 50)
print(f"Score: {result.overall_score}/100")
print(f"Summary: {result.summary}")
print("\nIssues Found:")
for issue in result.issues:
    print(f"\n  [{issue.severity.upper()}] {issue.category}")
    print(f"  {issue.message}")
    if issue.suggestion:
        print(f"  💡 Suggestion: {issue.suggestion}")
    if issue.line_numbers:
        print(f"  📍 Lines: {issue.line_numbers}")