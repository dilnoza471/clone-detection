const API_BASE = 'http://localhost:8000';

document.addEventListener('DOMContentLoaded', () => {
    const analyzeBtn = document.getElementById('analyzeBtn');
    const detectOnlyBtn = document.getElementById('detectOnlyBtn');
    const reviewOnlyBtn = document.getElementById('reviewOnlyBtn');
    const clearBtn = document.getElementById('clearBtn');
    const codeInput = document.getElementById('codeInput');
    const language = document.getElementById('language');
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');

    // Tab switching
    document.querySelectorAll('.tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            tab.classList.add('active');
            document.getElementById(tab.dataset.tab).classList.add('active');
        });
    });

    analyzeBtn.addEventListener('click', () => analyze('full'));
    detectOnlyBtn.addEventListener('click', () => analyze('detect'));
    reviewOnlyBtn.addEventListener('click', () => analyze('review'));
    clearBtn.addEventListener('click', () => {
        codeInput.value = '';
        document.getElementById('cloneResults').innerHTML = '';
        document.getElementById('reviewResults').innerHTML = '';
        document.getElementById('summaryContent').innerHTML = '';
    });

    async function analyze(mode) {
        const code = codeInput.value.trim();
        if (!code) {
            alert('Please paste some code to analyze.');
            return;
        }

        loading.classList.remove('hidden');
        results.classList.add('hidden');

        try {
            let endpoint = '/analyze';
            if (mode === 'detect') endpoint = '/detect-clones';
            if (mode === 'review') endpoint = '/review';

            const response = await fetch(`${API_BASE}${endpoint}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    code: code,
                    language: language.value,
                    threshold: 0.7
                })
            });

            const data = await response.json();
            
            loading.classList.add('hidden');
            results.classList.remove('hidden');

            // Debug: Log the response to see what we're getting
            console.log('API Response:', data);

            if (mode === 'detect' || mode === 'full') {
                renderCloneResults(data.clones || []);
            }
            if (mode === 'review' || mode === 'full') {
                renderReviewResults(data.review);
            }
            if (mode === 'full') {
                renderSummary(data);
            }

            // Auto-select appropriate tab
            if (mode === 'detect') {
                document.querySelector('[data-tab="clone-results"]').click();
            } else if (mode === 'review') {
                document.querySelector('[data-tab="review-results"]').click();
            } else {
                document.querySelector('[data-tab="summary"]').click();
            }

        } catch (error) {
            loading.classList.add('hidden');
            alert('Error analyzing code: ' + error.message);
            console.error('Full error:', error);
        }
    }

    function renderCloneResults(clones) {
        const container = document.getElementById('cloneResults');
        
        // Check if clones is valid and is an array
        if (!clones || !Array.isArray(clones) || clones.length === 0) {
            container.innerHTML = '<p style="color: #4ecdc4;">✅ No clones detected!</p>';
            return;
        }

        // Build the HTML
        let html = '';
        clones.forEach(clone => {
            html += `
                <div class="clone-item">
                    <div>
                        <span class="type">${clone.clone_type || 'Unknown'}</span>
                        <span class="similarity">Similarity: ${((clone.similarity_score || 0) * 100).toFixed(1)}%</span>
                        <span style="color: #888; font-size: 0.8rem; margin-left: 1rem;">${clone.location || ''}</span>
                    </div>
                    <div style="margin-top: 0.5rem;">
                        <details>
                            <summary>🔍 View Clone Details</summary>
                            <div style="margin-top: 0.5rem;">
                                <div style="background: #0a0a0f; padding: 0.5rem; border-radius: 4px; margin-bottom: 0.5rem; border-left: 3px solid #6c63ff;">
                                    <strong style="color: #6c63ff;">Original:</strong>
                                    <pre style="margin: 0.5rem 0 0 0; overflow-x: auto; font-size: 0.8rem; white-space: pre-wrap;">${escapeHtml(clone.original_code || 'No code available')}</pre>
                                </div>
                                <div style="background: #0a0a0f; padding: 0.5rem; border-radius: 4px; border-left: 3px solid #4ecdc4;">
                                    <strong style="color: #4ecdc4;">Clone:</strong>
                                    <pre style="margin: 0.5rem 0 0 0; overflow-x: auto; font-size: 0.8rem; white-space: pre-wrap;">${escapeHtml(clone.cloned_code || 'No code available')}</pre>
                                </div>
                            </div>
                        </details>
                    </div>
                </div>
            `;
        });
        
        container.innerHTML = html;
    }

    function renderReviewResults(review) {
        const container = document.getElementById('reviewResults');
        
        // Check if review exists and has issues
        if (!review) {
            container.innerHTML = '<p style="color: #888;">No review data available. Try running a full analysis.</p>';
            return;
        }

        // Check if issues exist and is an array
        const issues = review.issues || [];
        
        if (issues.length === 0) {
            container.innerHTML = `
                <div style="text-align: center; padding: 2rem;">
                    <div style="font-size: 3rem; margin-bottom: 1rem;">✅</div>
                    <h3 style="color: #4ecdc4;">No Issues Found!</h3>
                    <p style="color: #888;">Your code looks clean!</p>
                </div>
            `;
            return;
        }

        const scoreColor = review.overall_score >= 80 ? 'good' : 
                          review.overall_score >= 60 ? 'ok' : 'bad';

        let html = `
            <div class="score ${scoreColor}">
                Score: ${review.overall_score || 0}/100
            </div>
            <div style="margin-top: 1rem; color: #888; text-align: center;">
                ${issues.length} issue(s) found
            </div>
        `;

        issues.forEach(issue => {
            html += `
                <div class="issue-item">
                    <div>
                        <span class="severity ${issue.severity || 'info'}">${(issue.severity || 'INFO').toUpperCase()}</span>
                        <span style="color: #888; margin-left: 0.5rem;">${issue.category || 'general'}</span>
                    </div>
                    <div style="margin-top: 0.3rem;">${escapeHtml(issue.message || 'No message')}</div>
                    ${issue.suggestion ? `<div style="margin-top: 0.3rem; color: #4ecdc4; font-size: 0.9rem;">💡 ${escapeHtml(issue.suggestion)}</div>` : ''}
                    ${issue.line_numbers ? `<div style="margin-top: 0.3rem; color: #888; font-size: 0.8rem;">📍 Lines: ${issue.line_numbers.join(', ')}</div>` : ''}
                </div>
            `;
        });

        container.innerHTML = html;
    }

    function renderSummary(data) {
        const container = document.getElementById('summaryContent');
        
        // Get data with fallbacks
        const review = data.review || null;
        const clones = data.clones || [];
        const processingTime = data.processing_time || 0;

        let summaryText = `
            <div class="summary-text">
                <h3>📊 Analysis Summary</h3>
                <p><strong>Clones Found:</strong> ${clones.length}</p>
        `;

        if (review) {
            const issues = review.issues || [];
            summaryText += `
                <p><strong>Review Score:</strong> ${review.overall_score || 0}/100</p>
                <p><strong>Issues Found:</strong> ${issues.length}</p>
                <p><strong>Summary:</strong> ${review.summary || 'No summary available'}</p>
            `;
        } else {
            summaryText += `<p>No review performed.</p>`;
        }

        summaryText += `
                <p style="color: #888; font-size: 0.8rem; margin-top: 0.5rem;">
                    ⏱️ Processing time: ${processingTime.toFixed(2)}s
                </p>
            </div>
        `;

        container.innerHTML = summaryText;
    }

    // Helper function to escape HTML and prevent XSS
    function escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
});