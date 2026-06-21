// Initialize Socket.IO connection
const socket = io();

// Global variables
let currentSessionId = null;
const stages = [
    'Initializing',
    'Retrieving Documents',
    'Building Knowledge Graph',
    'Generating Hypotheses',
    'Designing Experiments',
    'Executing Experiments',
    'Analyzing Results',
    'Complete'
];

// Form submission
document.getElementById('researchForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const topic = document.getElementById('topicInput').value.trim();
    
    if (!topic) {
        alert('Please enter a research topic');
        return;
    }
    
    // Disable button
    const startBtn = document.getElementById('startBtn');
    startBtn.disabled = true;
    startBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Starting...';
    
    try {
        const response = await fetch('/start_research', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ topic })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentSessionId = data.session_id;
            showProgressSection();
        } else {
            alert('Error: ' + (data.error || 'Failed to start research'));
            startBtn.disabled = false;
            startBtn.innerHTML = '<i class="fas fa-rocket"></i> Start Research';
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to connect to server');
        startBtn.disabled = false;
        startBtn.innerHTML = '<i class="fas fa-rocket"></i> Start Research';
    }
});

// Show progress section
function showProgressSection() {
    document.getElementById('inputSection').style.display = 'none';
    document.getElementById('progressSection').style.display = 'block';
    document.getElementById('resultsSection').style.display = 'none';
}

// Show results section
function showResultsSection() {
    document.getElementById('inputSection').style.display = 'none';
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'block';
}

// Socket.IO event listeners
socket.on('progress', (data) => {
    if (data.session_id === currentSessionId) {
        updateProgress(data.progress, data.stage, data.message);
    }
});

socket.on('research_complete', async (data) => {
    if (data.session_id === currentSessionId) {
        await loadResults();
    }
});

socket.on('error', (data) => {
    if (data.session_id === currentSessionId) {
        alert('Error: ' + data.message);
        resetForm();
    }
});

// Update progress bar and stage
function updateProgress(progress, stage, message) {
    const progressBar = document.getElementById('progressBar');
    const progressText = document.getElementById('progressText');
    const currentStage = document.getElementById('currentStage');
    const stageMessage = document.getElementById('stageMessage');
    
    progressBar.style.width = progress + '%';
    progressText.textContent = progress + '%';
    currentStage.textContent = stage;
    stageMessage.textContent = message;
    
    // Add to timeline
    addTimelineItem(stage, message, progress === 100);
}

// Add timeline item
function addTimelineItem(stage, message, completed = false) {
    const timeline = document.getElementById('stageTimeline');
    
    // Check if item already exists
    const existingItem = document.querySelector(`[data-stage="${stage}"]`);
    if (existingItem) {
        if (completed) {
            existingItem.classList.add('completed');
        }
        return;
    }
    
    const item = document.createElement('div');
    item.className = 'timeline-item' + (completed ? ' completed' : '');
    item.setAttribute('data-stage', stage);
    item.innerHTML = `
        <i class="fas ${completed ? 'fa-check-circle' : 'fa-circle'}"></i>
        <div class="timeline-content">
            <h4>${stage}</h4>
            <p>${message}</p>
        </div>
    `;
    
    timeline.appendChild(item);
}

// Load research results
async function loadResults() {
    try {
        const response = await fetch(`/get_results/${currentSessionId}`);
        const data = await response.json();
        
        if (response.ok && data.status === 'completed') {
            // Display paper
            document.getElementById('paperContent').innerHTML = data.paper_html;
            
            // Display summary
            document.getElementById('topicSummary').textContent = data.topic;
            document.getElementById('iterationsSummary').textContent = data.results.iterations || '0';
            document.getElementById('hypothesesSummary').textContent = 
                (data.results.hypotheses || []).length;
            
            showResultsSection();
        }
    } catch (error) {
        console.error('Error loading results:', error);
        alert('Failed to load results');
    }
}

// Download file
function downloadFile(filename) {
    if (!currentSessionId) {
        alert('No active session');
        return;
    }
    
    window.location.href = `/download/${currentSessionId}/${filename}`;
}

// Reset form
function resetForm() {
    currentSessionId = null;
    document.getElementById('topicInput').value = '';
    document.getElementById('inputSection').style.display = 'block';
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultsSection').style.display = 'none';
    
    const startBtn = document.getElementById('startBtn');
    startBtn.disabled = false;
    startBtn.innerHTML = '<i class="fas fa-rocket"></i> Start Research';
    
    // Clear timeline
    document.getElementById('stageTimeline').innerHTML = '';
    
    // Reset progress
    document.getElementById('progressBar').style.width = '0%';
    document.getElementById('progressText').textContent = '0%';
}
