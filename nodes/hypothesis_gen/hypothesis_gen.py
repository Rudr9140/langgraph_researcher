"""
Hypothesis Generator: produces testable hypotheses from retrieved knowledge
"""
from typing import Dict, Any, List
from langchain_perplexity import ChatPerplexity
from langchain.prompts import ChatPromptTemplate
from dotenv import load_dotenv
load_dotenv()
import json


def hypothesis_generator_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate novel, testable hypotheses"""
    topic = state["topic"]
    docs = state["retrieved_docs"]
    kg_entities = state.get("kg_entities", [])
    
    llm = ChatPerplexity(model="sonar-pro", temperature=0.7)
    
    hypothesis_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a research scientist generating novel hypotheses.
        Based on the provided literature and knowledge graph entities, generate
        2-3 testable hypotheses that:
        1. Are novel (not directly stated in existing work)
        2. Are testable through computational experiments
        3. Build on existing knowledge
        4. Have clear success metrics
        
        Return JSON format with hypotheses."""),
        ("user", """Topic: {topic}
        
        Key Entities: {entities}
        
        Literature Summary:
        {literature}
        
        Generate hypotheses in this JSON format:
        {{
          "hypotheses": [
            {{
              "statement": "Clear hypothesis statement",
              "rationale": "Why this is worth testing",
              "testable_prediction": "Specific prediction",
              "success_metrics": ["metric1", "metric2"],
              "novelty_score": 0.8
            }}
          ]
        }}
        """)
    ])
    
    chain = hypothesis_prompt | llm
    
    # Prepare inputs
    entities_str = ", ".join([e.get("name", "") for e in kg_entities[:10]])
    literature_str = "\n\n".join([f"{d['source']}: {d['content'][:300]}..." for d in docs[:5]])
    
    response = chain.invoke({
        "topic": topic,
        "entities": entities_str,
        "literature": literature_str
    })
    
    try:
        result = json.loads(response.content)
        hypotheses = result.get("hypotheses", [])
    except:
        hypotheses = []
    
    return {
        "hypotheses": hypotheses,
        "messages": [f"Generated {len(hypotheses)} hypotheses"]
    }
