"""
Main LangGraph definition for the Autonomous Scientific Researcher
"""
from typing import TypedDict, Annotated, List, Dict, Any
from langgraph.graph import StateGraph, END
import operator
from dotenv import load_dotenv
load_dotenv()
from nodes.retriever.retriever import retriever_node
from nodes.kg_updater.kg_updater import kg_updater_node
from nodes.hypothesis_gen.hypothesis_gen import hypothesis_generator_node
from nodes.experiment_designer.experiment_designer import experiment_designer_node
from nodes.code_synth.code_synth import code_synthesizer_node
from nodes.runner.runner import sandbox_runner_node
from nodes.analyzer.analyzer import analyzer_node
from nodes.reviewer.reviewer import reviewer_node
from nodes.paper_writer.paper_writer import paper_writer_node


class ResearchState(TypedDict):
    """State that flows through the research pipeline"""
    topic: str
    retrieved_docs: List[Dict[str, Any]]
    kg_entities: List[Dict[str, Any]]
    hypotheses: List[Dict[str, Any]]
    experiment_plan: Dict[str, Any]
    generated_code: str
    dockerfile: str
    execution_results: Dict[str, Any]
    analysis: Dict[str, Any]
    review: Dict[str, Any]
    paper: str
    iterations: int
    error: str
    messages: Annotated[List[str], operator.add]


def should_redesign(state: ResearchState) -> str:
    """Conditional edge: check if experiment needs redesign"""
    review = state.get("review", {})
    iterations = state.get("iterations", 0)
    
    if review.get("needs_redesign", False) and iterations < 5:
        return "redesign"
    return "proceed"


def create_research_graph():
    """Build the LangGraph workflow"""
    workflow = StateGraph(ResearchState)
    
    # Add nodes
    workflow.add_node("retriever", retriever_node)
    workflow.add_node("kg_updater", kg_updater_node)
    workflow.add_node("hypothesis_generator", hypothesis_generator_node)
    workflow.add_node("experiment_designer", experiment_designer_node)
    workflow.add_node("code_synthesizer", code_synthesizer_node)
    workflow.add_node("sandbox_runner", sandbox_runner_node)
    workflow.add_node("analyzer", analyzer_node)
    workflow.add_node("reviewer", reviewer_node)
    workflow.add_node("paper_writer", paper_writer_node)
    
    # Define edges
    workflow.set_entry_point("retriever")
    workflow.add_edge("retriever", "kg_updater")
    workflow.add_edge("kg_updater", "hypothesis_generator")
    workflow.add_edge("hypothesis_generator", "experiment_designer")
    workflow.add_edge("experiment_designer", "code_synthesizer")
    workflow.add_edge("code_synthesizer", "sandbox_runner")
    workflow.add_edge("sandbox_runner", "analyzer")
    workflow.add_edge("analyzer", "reviewer")
    
    # Conditional edge for review
    workflow.add_conditional_edges(
        "reviewer",
        should_redesign,
        {
            "redesign": "experiment_designer",
            "proceed": "paper_writer"
        }
    )
    
    workflow.add_edge("paper_writer", END)
    
    return workflow.compile()
