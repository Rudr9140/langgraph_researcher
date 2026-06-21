"""
Analyzer: validates results and computes statistics
"""
from typing import Dict, Any
import numpy as np
from scipy import stats
from dotenv import load_dotenv
load_dotenv()


def analyzer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Perform statistical analysis on results"""
    execution_results = state["execution_results"]
    plan = state["experiment_plan"]
    
    metrics = execution_results.get("metrics", {})
    
    analysis = {
        "valid": execution_results["status"] == "success",
        "statistics": {},
        "confidence_intervals": {},
        "hypothesis_supported": False
    }
    
    # Perform statistical tests if data available
    if metrics and "results" in metrics:
        results_data = metrics["results"]
        
        # Calculate basic statistics
        if isinstance(results_data, list):
            data = np.array(results_data)
            analysis["statistics"] = {
                "mean": float(np.mean(data)),
                "std": float(np.std(data)),
                "median": float(np.median(data)),
                "min": float(np.min(data)),
                "max": float(np.max(data))
            }
            
            # 95% confidence interval
            confidence = 0.95
            ci = stats.t.interval(
                confidence,
                len(data) - 1,
                loc=np.mean(data),
                scale=stats.sem(data)
            )
            analysis["confidence_intervals"]["95%"] = {
                "lower": float(ci[0]),
                "upper": float(ci[1])
            }
    
    # Check if hypothesis is supported
    expected_metrics = plan.get("metrics", [])
    if metrics and expected_metrics:
        # Simple check: all expected metrics present
        analysis["hypothesis_supported"] = all(
            m in str(metrics) for m in expected_metrics
        )
    
    return {
        "analysis": analysis,
        "messages": [f"Analysis complete: valid={analysis['valid']}, supported={analysis['hypothesis_supported']}"]
    }
