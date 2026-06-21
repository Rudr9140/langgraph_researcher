"""
Experiment Designer: creates detailed experimental plans
"""
from typing import Dict, Any
from langchain_perplexity import ChatPerplexity
from langchain.prompts import ChatPromptTemplate
import json
from dotenv import load_dotenv
load_dotenv()

def experiment_designer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Design reproducible experiments for hypotheses"""
    hypotheses = state["hypotheses"]
    iterations = state.get("iterations", 0)
    
    llm = ChatPerplexity(model="sonar-pro", temperature=0.3)
    
    design_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert experimental designer.
        Create a detailed, reproducible experimental plan including:
        - Dataset requirements
        - Method/algorithm to implement
        - Baseline comparisons
        - Evaluation metrics
        - Statistical tests
        - Expected compute requirements
        
        Return structured JSON."""),
        ("user", """Design an experiment for this hypothesis:
        
        Hypothesis: {hypothesis}
        Prediction: {prediction}
        Metrics: {metrics}
        
        Return JSON:
        {{
          "experiment_name": "...",
          "dataset": {{"name": "...", "source": "...", "size": "..."}},
          "method": "Detailed algorithm description",
          "baseline": "What to compare against",
          "metrics": ["metric1", "metric2"],
          "statistical_tests": ["t-test", "..."],
          "compute_estimate": "GPU hours",
          "reproducibility_requirements": ["seed", "environment"]
        }}
        """)
    ])
    
    chain = design_prompt | llm
    
    # Design for first hypothesis
    if hypotheses:
        h = hypotheses[0]
        response = chain.invoke({
            "hypothesis": h.get("statement", ""),
            "prediction": h.get("testable_prediction", ""),
            "metrics": ", ".join(h.get("success_metrics", []))
        })
        
        try:
            plan = json.loads(response.content)
        except:
            plan = {}
    else:
        plan = {}
    
    return {
        "experiment_plan": plan,
        "iterations": iterations + 1,
        "messages": [f"Designed experiment: {plan.get('experiment_name', 'N/A')}"]
    }
