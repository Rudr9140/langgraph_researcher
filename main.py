import os
from dotenv import load_dotenv
from graph_definitions.research_graph import create_research_graph, ResearchState
from pathlib import Path
import json

load_dotenv()


def run_research(topic: str, output_dir: str = "./output"):
    """Run the complete research pipeline"""
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)
    
    # Initialize state
    initial_state: ResearchState = {
        "topic": topic,
        "retrieved_docs": [],
        "kg_entities": [],
        "hypotheses": [],
        "experiment_plan": {},
        "generated_code": "",
        "dockerfile": "",
        "execution_results": {},
        "analysis": {},
        "review": {},
        "paper": "",
        "iterations": 0,
        "error": "",
        "messages": []
    }
    
    # Create and run graph
    print(f"Starting research on topic: {topic}")
    graph = create_research_graph()
    print("Graph created. Executing...")
    
    # Execute
    final_state = graph.invoke(initial_state)
    
    # Save outputs
    print("\nSaving outputs...")
    
    # Save paper
    with open(output_path / "research_paper.md", "w", encoding="utf-8") as f:
        f.write(final_state["paper"])
    
    # Save experiment code
    with open(output_path / "experiment.py", "w", encoding="utf-8") as f:
        f.write(final_state["generated_code"])
    
    # Save Dockerfile
    with open(output_path / "Dockerfile", "w", encoding="utf-8") as f:
        f.write(final_state["dockerfile"])
    
    # Save results
    with open(output_path / "results.json", "w", encoding="utf-8") as f:
        json.dump({
            "topic": final_state["topic"],
            "hypotheses": final_state["hypotheses"],
            "experiment_plan": final_state["experiment_plan"],
            "analysis": final_state["analysis"],
            "review": final_state["review"],
            "iterations": final_state["iterations"],
            "messages": final_state["messages"]
        }, f, indent=2)
    
    print(f"\nResearch complete! Outputs saved to {output_dir}")
    print(f"Iterations: {final_state['iterations']}")
    print(f"Hypothesis supported: {final_state['analysis'].get('hypothesis_supported', False)}")
    
    return final_state


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python main.py 'your research topic'")
        sys.exit(1)
    
    topic = sys.argv[1]
    run_research(topic)
