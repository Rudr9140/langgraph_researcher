import os
import sys
from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import threading
import uuid
from pathlib import Path
import json
import markdown
from dotenv import load_dotenv

# Import your research function
from main import run_research, ResearchState
from graph_definitions.research_graph import create_research_graph

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-here')
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Store active research sessions
active_sessions = {}


@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')


@app.route('/start_research', methods=['POST'])
def start_research():
    """Start a new research task"""
    data = request.json
    topic = data.get('topic', '')
    
    if not topic:
        return jsonify({'error': 'Topic is required'}), 400
    
    # Generate unique session ID
    session_id = str(uuid.uuid4())
    output_dir = f"./output/{session_id}"
    
    # Create output directory
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Store session info
    active_sessions[session_id] = {
        'topic': topic,
        'status': 'running',
        'output_dir': output_dir
    }
    
    # Start research in background thread
    thread = threading.Thread(
        target=run_research_with_progress,
        args=(topic, output_dir, session_id)
    )
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'session_id': session_id,
        'message': 'Research started successfully'
    })


def run_research_with_progress(topic, output_dir, session_id):
    """Run research with progress updates via WebSocket"""
    try:
        # Emit progress updates
        socketio.emit('progress', {
            'session_id': session_id,
            'stage': 'Initializing',
            'message': 'Setting up research environment...',
            'progress': 10
        })
        
        # Initialize state
        initial_state = {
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
        
        socketio.emit('progress', {
            'session_id': session_id,
            'stage': 'Retrieving Documents',
            'message': 'Searching for relevant research papers...',
            'progress': 20
        })
        
        # Create graph
        graph = create_research_graph()
        
        socketio.emit('progress', {
            'session_id': session_id,
            'stage': 'Building Knowledge Graph',
            'message': 'Extracting entities and relationships...',
            'progress': 35
        })
        
        socketio.emit('progress', {
            'session_id': session_id,
            'stage': 'Generating Hypotheses',
            'message': 'Creating research hypotheses...',
            'progress': 50
        })
        
        socketio.emit('progress', {
            'session_id': session_id,
            'stage': 'Designing Experiments',
            'message': 'Planning experimental approach...',
            'progress': 60
        })
        
        # Execute graph
        final_state = graph.invoke(initial_state)
        
        socketio.emit('progress', {
            'session_id': session_id,
            'stage': 'Analyzing Results',
            'message': 'Processing experimental outcomes...',
            'progress': 80
        })
        
        # Save outputs
        output_path = Path(output_dir)
        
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
        
        # Update session status
        active_sessions[session_id]['status'] = 'completed'
        active_sessions[session_id]['final_state'] = final_state
        
        socketio.emit('progress', {
            'session_id': session_id,
            'stage': 'Complete',
            'message': 'Research completed successfully!',
            'progress': 100
        })
        
        socketio.emit('research_complete', {
            'session_id': session_id,
            'iterations': final_state['iterations'],
            'hypothesis_supported': final_state['analysis'].get('hypothesis_supported', False)
        })
        
    except Exception as e:
        active_sessions[session_id]['status'] = 'error'
        active_sessions[session_id]['error'] = str(e)
        
        socketio.emit('error', {
            'session_id': session_id,
            'message': f'Error during research: {str(e)}'
        })


@app.route('/get_results/<session_id>', methods=['GET'])
def get_results(session_id):
    """Get research results for a session"""
    if session_id not in active_sessions:
        return jsonify({'error': 'Session not found'}), 404
    
    session_info = active_sessions[session_id]
    
    if session_info['status'] != 'completed':
        return jsonify({
            'status': session_info['status'],
            'message': 'Research not yet completed'
        })
    
    output_dir = session_info['output_dir']
    
    # Read the research paper
    paper_path = Path(output_dir) / "research_paper.md"
    if paper_path.exists():
        with open(paper_path, 'r', encoding='utf-8') as f:
            paper_md = f.read()
            paper_html = markdown.markdown(
                paper_md,
                extensions=['extra', 'codehilite', 'tables', 'fenced_code']
            )
    else:
        paper_html = "<p>Research paper not found</p>"
    
    # Read results JSON
    results_path = Path(output_dir) / "results.json"
    if results_path.exists():
        with open(results_path, 'r', encoding='utf-8') as f:
            results = json.load(f)
    else:
        results = {}
    
    return jsonify({
        'status': 'completed',
        'paper_html': paper_html,
        'results': results,
        'topic': session_info['topic']
    })


@app.route('/download/<session_id>/<filename>', methods=['GET'])
def download_file(session_id, filename):
    """Download generated files"""
    if session_id not in active_sessions:
        return jsonify({'error': 'Session not found'}), 404
    
    output_dir = active_sessions[session_id]['output_dir']
    file_path = Path(output_dir) / filename
    
    if not file_path.exists():
        return jsonify({'error': 'File not found'}), 404
    
    from flask import send_file
    return send_file(file_path, as_attachment=True)


if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
