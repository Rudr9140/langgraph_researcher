"""
Code Synthesizer: generates executable Python code and Dockerfile
"""
from typing import Dict, Any
from langchain_perplexity import ChatPerplexity
from langchain.prompts import ChatPromptTemplate
from dotenv import load_dotenv
load_dotenv()

def code_synthesizer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Synthesize executable experiment code"""
    plan = state["experiment_plan"]
    
    llm = ChatPerplexity(model="sonar-pro", temperature=0.2)
    
    code_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert Python programmer.
        Generate complete, executable Python code for the experiment.
        Include:
        - Data loading
        - Model/method implementation
        - Training loop
        - Evaluation
        - Result logging to JSON
        
        Code must be self-contained and reproducible."""),
        ("user", """Generate Python code for:
        
        Experiment: {experiment_name}
        Dataset: {dataset}
        Method: {method}
        Metrics: {metrics}
        
        Return complete Python script that saves results to results.json
        """)
    ])
    
    dockerfile_prompt = ChatPromptTemplate.from_messages([
        ("system", "Generate a Dockerfile for this Python experiment."),
        ("user", """Create Dockerfile with:
        - Python 3.10 base
        - Required dependencies
        - Copy experiment code
        - Set working directory
        - Run command
        
        Experiment name: {experiment_name}
        """)
    ])
    
    code_chain = code_prompt | llm
    dockerfile_chain = dockerfile_prompt | llm
    
    # Generate code
    code_response = code_chain.invoke({
        "experiment_name": plan.get("experiment_name", "experiment"),
        "dataset": str(plan.get("dataset", {})),
        "method": plan.get("method", ""),
        "metrics": ", ".join(plan.get("metrics", []))
    })
    
    # Generate Dockerfile
    dockerfile_response = dockerfile_chain.invoke({
        "experiment_name": plan.get("experiment_name", "experiment")
    })
    
    generated_code = code_response.content.replace("``````", "").strip()
    dockerfile = dockerfile_response.content.replace("``````", "").strip()
    
    return {
        "generated_code": generated_code,
        "dockerfile": dockerfile,
        "messages": ["Generated experiment code and Dockerfile"]
    }
