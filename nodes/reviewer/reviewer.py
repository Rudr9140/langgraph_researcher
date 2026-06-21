"""
Reviewer: critiques results and decides if redesign needed
"""
from typing import Dict, Any
from langchain_perplexity import ChatPerplexity
from langchain.prompts import ChatPromptTemplate
import json
from dotenv import load_dotenv
load_dotenv()

def reviewer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Review experimental results and provide critique"""
    analysis = state["analysis"]
    execution_results = state["execution_results"]
    plan = state["experiment_plan"]
    iterations = state["iterations"]
    
    llm = ChatPerplexity(model="sonar-pro", temperature=0.3)
    
    review_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a peer reviewer evaluating experimental results.
        Assess:
        1. Validity of results
        2. Statistical significance
        3. Whether hypothesis is supported
        4. Potential issues or confounds
        5. Whether experiment needs redesign
        
        Be critical but fair."""),
        ("user", """Review this experiment:
        
        Plan: {plan}
        Execution Status: {status}
        Analysis: {analysis}
        Iteration: {iteration}
        
        Return JSON:
        {{
          "overall_quality": "excellent/good/poor",
          "issues": ["issue1", "issue2"],
          "strengths": ["strength1"],
          "needs_redesign": false,
          "redesign_suggestions": ["suggestion1"],
          "confidence_score": 0.85
        }}
        """)
    ])
    
    chain = review_prompt | llm
    
    response = chain.invoke({
        "plan": str(plan),
        "status": execution_results.get("status", "unknown"),
        "analysis": str(analysis),
        "iteration": iterations
    })
    
    try:
        review = json.loads(response.content)
    except:
        review = {
            "overall_quality": "poor",
            "issues": ["Failed to parse review"],
            "needs_redesign": False,
            "confidence_score": 0.0
        }
    
    # Don't redesign if too many iterations
    if iterations >= 5:
        review["needs_redesign"] = False
    
    return {
        "review": review,
        "messages": [f"Review: {review.get('overall_quality', 'N/A')}, redesign={review.get('needs_redesign', False)}"]
    }
