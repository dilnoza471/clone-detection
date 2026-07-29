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
        }
    }

    function renderCloneResults(clones) {
        const container = document.getElementById('cloneResults');
        if (!clones || clones.length === 0) {
            container.innerHTML = '<p style="color: #4ecdc4;">✅ No clones detected!</p>';
            return;
        }

        container.innerHTML = clones.map(clone => `
            <div class="clone-item">
                <div>
                    <span class="type">${clone.clone_type || 'Unknown'}</span>
                    <span class="similarity">Similarity: ${(clone.similarity_score * 100).toFixed(1)}%</span>
                </div>
                <div style="margin-top: 0.5rem;">
                    <details>
                        <summary>View clone details</summary>
                        <pre style="background: #0a0a0f; padding: 0.5rem; border-radius: 4px; overflow-x: auto; margin-top: 0.5rem; font-size: 0.8rem;">${clone.cloned_code || 'No code available'}</pre>
                    </details>
                </div>
            </div>
        `).join('');
    }

    function renderReviewResults(review) {
        const container = document.getElementById('reviewResults');
        if (!review) {
            container.innerHTML = '<p>No review data available.</p>';
            return;
        }

        const scoreColor = review.overall_score >= 80 ? 'good' : 
                          review.overall_score >= 60 ? 'ok' : 'bad';

        container.innerHTML = `
            <div class="score ${scoreColor}">
                Score: ${review.overall_score}/100
            </div>
            ${review.issues.map(issue => `
                <div class="issue-item">
                    <div>
                        <span class="severity ${issue.severity}">${issue.severity.toUpperCase()}</span>
                        <span style="color: #888; margin-left: 0.5rem;">${issue.category}</span>
                    </div>
                    <div style="margin-top: 0.3rem;">${issue.message}</div>
                    ${issue.suggestion ? `<div style="margin-top: 0.3rem; color: #4ecdc4; font-size: 0.9rem;">💡 ${issue.suggestion}</div>` : ''}
                    ${issue.line_numbers ? `<div style="margin-top: 0.3rem; color: #888; font-size: 0.8rem;">Lines: ${issue.line_numbers.join(', ')}</div>` : ''}
                </div>
            `).join('')}
        `;
    }

    function renderSummary(data) {
        const container = document.getElementById('summaryContent');
        const review = data.review;
        const clones = data.clones || [];

        container.innerHTML = `
            <div class="summary-text">
                <h3>Analysis Summary</h3>
                <p><strong>Clones Found:</strong> ${clones.length}</p>
                ${review ? `
                    <p><strong>Review Score:</strong> ${review.overall_score}/100</p>
                    <p><strong>Issues Found:</strong> ${review.issues ? review.issues.length : 0}</p>
                    <p><strong>Summary:</strong> ${review.summary || 'No summary available'}</p>
                ` : '<p>No review performed.</p>'}
                <p style="color: #888; font-size: 0.8rem; margin-top: 0.5rem;">
                    Processing time: ${(data.processing_time || 0).toFixed(2)}s
                </p>
            </div>
        `;
    }
});