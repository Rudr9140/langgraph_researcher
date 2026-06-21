"""
Sandbox Runner: executes code in isolated Docker container
"""
import os
from typing import Dict, Any
import docker
import json
import tempfile
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

def sandbox_runner_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Execute code in sandboxed environment"""
    code = state["generated_code"]
    dockerfile = state["dockerfile"]
    timeout = int(os.getenv("SANDBOX_TIMEOUT", "300"))
    
    try:
        client = docker.from_env()
        
        # Create temporary directory for build context
        with tempfile.TemporaryDirectory() as tmpdir:
            tmppath = Path(tmpdir)
            
            # Write files
            (tmppath / "experiment.py").write_text(code)
            (tmppath / "Dockerfile").write_text(dockerfile)
            
            # Build image
            image, build_logs = client.images.build(
                path=str(tmppath),
                tag="research-experiment:latest",
                rm=True
            )
            
            # Run container with resource limits
            container = client.containers.run(
                image.id,
                command="python experiment.py",
                detach=True,
                mem_limit="2g",
                cpu_period=100000,
                cpu_quota=50000,  # 50% of one core
                network_disabled=False,
                remove=True
            )
            
            # Wait for completion
            result = container.wait(timeout=timeout)
            logs = container.logs().decode('utf-8')
            
            # Try to extract results.json from logs or container
            execution_results = {
                "status": "success" if result["StatusCode"] == 0 else "failed",
                "exit_code": result["StatusCode"],
                "logs": logs,
                "metrics": {}
            }
            
            # Parse results if available
            try:
                # Look for JSON in logs
                for line in logs.split("\n"):
                    if line.startswith("{") and "results" in line:
                        execution_results["metrics"] = json.loads(line)
            except:
                pass
                
    except docker.errors.DockerException as e:
        execution_results = {
            "status": "error",
            "error": str(e),
            "logs": "",
            "metrics": {}
        }
    except Exception as e:
        execution_results = {
            "status": "error",
            "error": str(e),
            "logs": "",
            "metrics": {}
        }
    
    return {
        "execution_results": execution_results,
        "messages": [f"Execution {execution_results['status']}: {execution_results.get('exit_code', 'N/A')}"]
    }
