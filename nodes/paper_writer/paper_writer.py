"""
Paper Writer: generates structured research paper with citations
"""
from typing import Dict, Any
from langchain_perplexity import ChatPerplexity
from langchain.prompts import ChatPromptTemplate
from datetime import datetime
from dotenv import load_dotenv
load_dotenv()

def paper_writer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate final research paper"""
    topic = state["topic"]
    hypotheses = state["hypotheses"]
    plan = state["experiment_plan"]
    analysis = state["analysis"]
    review = state["review"]
    retrieved_docs = state["retrieved_docs"]
    
    llm = ChatPerplexity(model="sonar-pro", temperature=0.5)
    
    paper_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are writing a research paper in standard academic format.
        Include:
        - Title
        - Abstract
        - Introduction (with citations)
        - Methods
        - Results
        - Discussion
        - Conclusions
        - References
        
        Use formal academic language."""),
        ("user", """Write a research paper for:
        
        Topic: {topic}
        Hypothesis: {hypothesis}
        Methods: {methods}
        Results: {results}
        Review: {review}
        
        Available sources for citation:
        {sources}
        
        Format in Markdown.
        """)
    ])
    
    chain = paper_prompt | llm
    
    # Prepare inputs
    hypothesis_text = hypotheses[0].get("statement", "") if hypotheses else "N/A"
    methods_text = str(plan.get("method", ""))
    results_text = str(analysis.get("statistics", {}))
    review_text = str(review)
    sources_text = "\n".join([f"[{i+1}] {d['source']}" for i, d in enumerate(retrieved_docs[:10])])
    
    response = chain.invoke({
        "topic": topic,
        "hypothesis": hypothesis_text,
        "methods": methods_text,
        "results": results_text,
        "review": review_text,
        "sources": sources_text
    })
    
    paper = response.content
    
    # Add metadata
    metadata = f"""---
Generated: {datetime.now().isoformat()}
Topic: {topic}
Iterations: {state.get('iterations', 0)}
Hypothesis Supported: {analysis.get('hypothesis_supported', False)}
---

"""
    
    final_paper = metadata + paper
    
    return {
        "paper": final_paper,
        "messages": ["Research paper generated successfully"]
    }
