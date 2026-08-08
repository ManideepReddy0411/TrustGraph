// ==========================================================================
// Application State
// ==========================================================================
const state = {
    activeTab: 'dashboard',
    cases: [],
    selectedCaseId: null,
    appeals: [],
    network: null, // Vis.js Network instance
    charts: {
        sellerSize: null,
        sellerTenure: null,
        courierCohort: null
    }
};

// API Base URL (Dynamic)
const API_BASE = window.location.origin;

// ==========================================================================
// App Initialization
// ==========================================================================
document.addEventListener('DOMContentLoaded', () => {
    setupTabNavigation();
    initApp();
});

function initApp() {
    fetchDashboardStats();
    fetchCases();
    fetchAppeals();
    loadActorSimulatorProfiles();
    
    // Auto-refresh stats and cases every 30 seconds
    setInterval(() => {
        if (state.activeTab === 'dashboard') {
            fetchDashboardStats();
        } else if (state.activeTab === 'cases') {
            fetchCases();
        }
    }, 30000);
}

// ==========================================================================
// Navigation & Tab Management
// ==========================================================================
function setupTabNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const tabId = item.getAttribute('data-tab');
            switchTab(tabId);
        });
    });
}

function switchTab(tabId) {
    state.activeTab = tabId;
    
    // Update active nav button
    document.querySelectorAll('.nav-item').forEach(btn => {
        btn.classList.remove('active');
        if (btn.getAttribute('data-tab') === tabId) {
            btn.classList.add('active');
        }
    });

    // Update active panel
    document.querySelectorAll('.tab-pane').forEach(panel => {
        panel.classList.remove('active');
    });
    
    const targetPanel = document.getElementById(`tab-${tabId}`);
    if (targetPanel) {
        targetPanel.classList.add('active');
    }

    // Set page header title
    const titleEl = document.getElementById('page-title');
    const subtitleEl = document.getElementById('page-subtitle');
    
    switch (tabId) {
        case 'dashboard':
            titleEl.textContent = "Analytics Dashboard";
            subtitleEl.textContent = "Platform health, cohort statistics, and fairness reporting";
            fetchDashboardStats();
            break;
        case 'cases':
            titleEl.textContent = "Security Cases Directory";
            subtitleEl.textContent = "Investigate multi-actor collusion rings and review graph evidence";
            fetchCases();
            break;
        case 'appeals':
            titleEl.textContent = "Appeals Review Desk";
            subtitleEl.textContent = "SLA-tracked livelihood appeals submitted by affected partners";
            fetchAppeals();
            break;
        case 'actor-portal':
            titleEl.textContent = "Actor Portal Simulator";
            subtitleEl.textContent = "Simulate the merchant/courier portal interface and test livelihood guardrails";
            loadActorSimulatorProfiles();
            break;
        case 'simulator':
            titleEl.textContent = "Scenario Injector Console";
            subtitleEl.textContent = "Inject synthetic order logs and evaluate graph anomaly detection";
            break;
    }
}

// ==========================================================================
// API Operations
// ==========================================================================

// 1. Fetch KPI & Fairness Charts data
async function fetchDashboardStats() {
    try {
        const res = await fetch(`${API_BASE}/api/dashboard/stats`);
        if (!res.ok) throw new Error("Failed to load dashboard metrics");
        const stats = await res.ok ? await res.json() : {};
        
        // Update KPIs
        document.getElementById('kpi-orders').textContent = stats.total_orders || 0;
        document.getElementById('kpi-cases').textContent = stats.total_cases || 0;
        document.getElementById('kpi-hours').textContent = `${stats.investigator_hours_saved || 0} hrs`;
        document.getElementById('appeals-badge').textContent = stats.pending_appeals || 0;
        
        // Render fairness charts
        renderFairnessCharts(stats.fairness_metrics);
    } catch (err) {
        showToast(err.message, "error");
    }
}

// 2. Fetch all Cases
async function fetchCases() {
    try {
        const res = await fetch(`${API_BASE}/api/cases`);
        if (!res.ok) throw new Error("Failed to load case history");
        const cases = await res.json();
        state.cases = cases;
        
        // Populate case lists
        renderCaseListSidebar(cases);
        renderDashboardIncidentFeed(cases);
        
        // If a case is already selected, re-render it to get fresh updates
        if (state.selectedCaseId) {
            fetchCaseDetail(state.selectedCaseId);
        }
    } catch (err) {
        showToast(err.message, "error");
    }
}

// 3. Fetch Case Detail & Graph
async function fetchCaseDetail(caseId) {
    try {
        state.selectedCaseId = caseId;
        const res = await fetch(`${API_BASE}/api/cases/${caseId}`);
        if (!res.ok) throw new Error("Failed to load case profile");
        const caseObj = await res.json();
        
        // Update sidebar selection styles
        document.querySelectorAll('.case-card').forEach(card => {
            card.classList.remove('active');
            if (card.getAttribute('data-case-id') === caseId) {
                card.classList.add('active');
            }
        });
        
        renderCaseWorkspace(caseObj);
    } catch (err) {
        showToast(err.message, "error");
    }
}

// 4. Update Case Remediation (Manual override)
async function remediateCase(caseId, status) {
    try {
        const res = await fetch(`${API_BASE}/api/cases/${caseId}/remediate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status })
        });
        if (!res.ok) throw new Error("Failed to apply remediation");
        const responseData = await res.json();
        
        showToast(`Remediation applied: Account is now ${responseData.actor_status}`, "success");
        
        // Reload details & stats
        fetchDashboardStats();
        fetchCases();
    } catch (err) {
        showToast(err.message, "error");
    }
}

// 5. Fetch Appeals List
async function fetchAppeals() {
    try {
        const res = await fetch(`${API_BASE}/api/appeals`);
        if (!res.ok) throw new Error("Failed to fetch appeals list");
        const appeals = await res.json();
        state.appeals = appeals;
        
        // Update badge count
        document.getElementById('appeals-badge').textContent = appeals.length;
        
        renderAppealsTable(appeals);
    } catch (err) {
        showToast(err.message, "error");
    }
}

// 6. Resolve Appeal
async function resolveAppeal(appealId, status) {
    const comments = prompt(`Reasoning comments for setting appeal to ${status}:`, "");
    if (comments === null) return; // cancel
    
    try {
        const res = await fetch(`${API_BASE}/api/appeals/${appealId}/resolve`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status, comments })
        });
        if (!res.ok) throw new Error("Failed to process appeal decision");
        
        showToast(`Appeal ${status === 'Approved' ? 'GRANTED' : 'DENIED'} successfully.`, "success");
        fetchAppeals();
        fetchDashboardStats();
        fetchCases();
    } catch (err) {
        showToast(err.message, "error");
    }
}

// 7. Reset simulation database
async function resetSimulation() {
    try {
        const res = await fetch(`${API_BASE}/api/simulation/reset`, { method: 'POST' });
        if (!res.ok) throw new Error("Reset failed");
        
        showToast("Database seeded and anomaly scanning rerun!", "success");
        state.selectedCaseId = null;
        initApp();
        switchTab('dashboard');
    } catch (err) {
        showToast(err.message, "error");
    }
}

// 8. Inject Custom Order
async function injectCustomOrder(event) {
    event.preventDefault();
    
    const payload = {
        customer_id: document.getElementById('inject-cust').value,
        seller_id: document.getElementById('inject-seller').value,
        delivery_partner_id: document.getElementById('inject-courier').value,
        amount: parseFloat(document.getElementById('inject-amount').value),
        customer_ip: document.getElementById('inject-ip').value,
        device_id: document.getElementById('inject-device').value,
        shipping_address: document.getElementById('inject-address').value,
        trigger_impossible_delivery: document.getElementById('inject-impossible').checked
    };
    
    try {
        const res = await fetch(`${API_BASE}/api/simulation/trigger-order`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        if (!res.ok) throw new Error("Order injection failed");
        const result = await res.json();
        
        showToast(`Transaction ${result.order_id} injected! Anomaly detection evaluated.`, "success");
        
        // Refresh states and switch to cases list
        fetchDashboardStats();
        fetchCases();
        switchTab('cases');
    } catch (err) {
        showToast(err.message, "error");
    }
}

// ==========================================================================
// Render Helpers
// ==========================================================================

// Render case cards in the sidebar
function renderCaseListSidebar(cases) {
    const container = document.getElementById('case-list-container');
    container.innerHTML = '';
    
    if (cases.length === 0) {
        container.innerHTML = '<div class="list-placeholder">No security cases logged.</div>';
        return;
    }
    
    cases.forEach(c => {
        const card = document.createElement('div');
        card.className = `case-card ${state.selectedCaseId === c.id ? 'active' : ''}`;
        card.setAttribute('data-case-id', c.id);
        card.onclick = () => fetchCaseDetail(c.id);
        
        // Status Badge Style
        let badgeClass = 'badge-info';
        if (c.status === 'Suspended') badgeClass = 'badge-danger';
        else if (c.status === 'Soft Hold') badgeClass = 'badge-warning';
        else if (c.status === 'Cleared') badgeClass = 'badge-success';
        
        card.innerHTML = `
            <div class="case-card-header">
                <span class="case-card-title">${c.title}</span>
                <span class="case-card-risk text-alert">${(c.risk_score * 100).toFixed(0)}%</span>
            </div>
            <div class="case-card-header mt-1">
                <span class="case-card-actor"><i class="fa-solid fa-user-shield"></i> ${c.main_actor_type}: ${c.main_actor_id}</span>
                <span class="badge ${badgeClass}" style="font-size: 8px; padding: 2px 6px;">${c.status}</span>
            </div>
        `;
        container.appendChild(card);
    });
}

// Filter case list sidebar based on search query
function filterCases() {
    const query = document.getElementById('case-search').value.toLowerCase();
    const caseCards = document.querySelectorAll('.case-card');
    
    caseCards.forEach(card => {
        const idText = card.getAttribute('data-case-id').toLowerCase();
        const contentText = card.innerText.toLowerCase();
        if (idText.includes(query) || contentText.includes(query)) {
            card.style.display = 'block';
        } else {
            card.style.display = 'none';
        }
    });
}

// Render incident alerts feed in Dashboard
function renderDashboardIncidentFeed(cases) {
    const container = document.getElementById('dashboard-incident-list');
    container.innerHTML = '';
    
    if (cases.length === 0) {
        container.innerHTML = '<div class="list-placeholder">All systems nominal. No incidents.</div>';
        return;
    }
    
    cases.slice(0, 5).forEach(c => {
        const item = document.createElement('div');
        item.className = 'feed-item';
        item.onclick = () => {
            switchTab('cases');
            fetchCaseDetail(c.id);
        };
        
        let riskClass = 'text-success';
        if (c.risk_score >= 0.90) riskClass = 'text-alert';
        else if (c.risk_score >= 0.70) riskClass = 'text-warning';
        
        item.innerHTML = `
            <div class="feed-left">
                <span class="feed-title">${c.title}</span>
                <span class="feed-actor">${c.main_actor_type} ID: ${c.main_actor_id}</span>
            </div>
            <div class="feed-right">
                <span class="feed-risk ${riskClass}">${(c.risk_score * 100).toFixed(0)}% Risk</span>
                <span class="badge ${c.status === 'Suspended' ? 'badge-danger' : c.status === 'Soft Hold' ? 'badge-warning' : 'badge-info'}" style="font-size: 8px; padding: 1px 4px;">${c.status}</span>
            </div>
        `;
        container.appendChild(item);
    });
}

// Render selected Case Detail Workspace
function renderCaseWorkspace(c) {
    const container = document.getElementById('case-details-panel');
    container.innerHTML = '';
    
    let statusBadgeClass = 'badge-info';
    if (c.status === 'Suspended') statusBadgeClass = 'badge-danger';
    else if (c.status === 'Soft Hold') statusBadgeClass = 'badge-warning';
    else if (c.status === 'Cleared') statusBadgeClass = 'badge-success';

    const header = document.createElement('div');
    header.className = 'case-detail-header';
    header.innerHTML = `
        <div class="case-title-area">
            <h3>${c.title}</h3>
            <div class="case-meta">
                <span><strong>Case Ref:</strong> ${c.id}</span>
                <span><strong>Target:</strong> ${c.main_actor_type} (${c.main_actor_id})</span>
                <span><strong>Triggered:</strong> ${new Date(c.created_at).toLocaleString()}</span>
            </div>
        </div>
        <div class="case-risk-badge">
            <h4 class="text-alert">${(c.risk_score * 100).toFixed(0)}%</h4>
            <span>Risk Index</span>
            <div class="mt-2">
                <span class="badge ${statusBadgeClass}">${c.status}</span>
            </div>
        </div>
    `;
    container.appendChild(header);

    // Evidence trail summary (Plain text auditability)
    const evidenceBox = document.createElement('div');
    evidenceBox.className = 'evidence-section';
    evidenceBox.innerHTML = `
        <h4>Audit Trial Plain Evidence</h4>
        <p class="evidence-desc"><i class="fa-solid fa-file-invoice text-purple"></i> ${c.evidence_summary}</p>
    `;
    container.appendChild(evidenceBox);

    // Graph Workspace Element
    const graphBox = document.createElement('div');
    graphBox.className = 'graph-workspace';
    graphBox.innerHTML = `
        <h4>Network Relations (Collusion Cycle)</h4>
        <div class="network-canvas-container">
            <div id="network-canvas"></div>
        </div>
    `;
    container.appendChild(graphBox);

    // Investigator Action Panel
    const actionBox = document.createElement('div');
    actionBox.className = 'remediation-section';
    actionBox.innerHTML = `
        <h4>Graduated Action Protocol (Remediation)</h4>
        <div class="action-buttons">
            <button class="btn btn-danger" onclick="remediateCase('${c.id}', 'Suspended')">
                <i class="fa-solid fa-ban"></i> Enforce Suspension
            </button>
            <button class="btn btn-warning" onclick="remediateCase('${c.id}', 'Soft Hold')">
                <i class="fa-solid fa-hourglass-half"></i> Apply Payout Hold
            </button>
            <button class="btn btn-success" onclick="remediateCase('${c.id}', 'Cleared')">
                <i class="fa-solid fa-check"></i> Clear Case
            </button>
            <button class="btn btn-secondary" onclick="remediateCase('${c.id}', 'Investigation')">
                <i class="fa-solid fa-magnifying-glass"></i> Route to Investigation
            </button>
        </div>
    `;
    container.appendChild(actionBox);

    // Render the Network Graph inside the canvas
    setTimeout(() => {
        drawNetworkGraph(c.evidence_trail);
    }, 50);
}

// Render Appeals Queue Table
function renderAppealsTable(appeals) {
    const tbody = document.getElementById('appeals-table-body');
    tbody.innerHTML = '';
    
    if (appeals.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="7" class="table-placeholder">No active appeals pending review. SLA is healthy.</td>
            </tr>
        `;
        return;
    }
    
    appeals.forEach(a => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${a.id}</td>
            <td><strong>${a.actor_type}</strong></td>
            <td><code>${a.actor_id}</code></td>
            <td>
                <strong>${a.case_title}</strong><br>
                <small style="color: var(--text-secondary); max-width: 300px; display: inline-block; text-overflow: ellipsis; overflow: hidden; white-space: nowrap;">${a.evidence_summary}</small>
            </td>
            <td style="max-width: 250px;"><em>"${a.justification}"</em></td>
            <td>${new Date(a.created_at).toLocaleString()}</td>
            <td>
                <div style="display: flex; gap: 8px;">
                    <button class="btn btn-success" style="padding: 6px 12px; font-size: 11px;" onclick="resolveAppeal(${a.id}, 'Approved')">
                        <i class="fa-solid fa-thumbs-up"></i> Approve
                    </button>
                    <button class="btn btn-danger" style="padding: 6px 12px; font-size: 11px;" onclick="resolveAppeal(${a.id}, 'Rejected')">
                        <i class="fa-solid fa-thumbs-down"></i> Reject
                    </button>
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// ==========================================================================
// Chart.js Setup & rendering
// ==========================================================================
function renderFairnessCharts(data) {
    if (!data) return;

    const chartConfigs = [
        {
            key: 'sellerSize',
            elementId: 'chart-seller-size',
            labels: ['Small', 'Medium', 'Large'],
            values: [data.seller_size.Small.rate, data.seller_size.Medium.rate, data.seller_size.Large.rate],
            title: 'Seller Size Action %',
            colors: ['#F59E0B', '#3B82F6', '#10B981']
        },
        {
            key: 'sellerTenure',
            elementId: 'chart-seller-tenure',
            labels: ['New (<6m)', 'Tenured (>=6m)'],
            values: [data.seller_tenure['New (<6m)'].rate, data.seller_tenure['Tenured (>=6m)'].rate],
            title: 'Seller Tenure Action %',
            colors: ['#EF4444', '#3B82F6']
        },
        {
            key: 'courierCohort',
            elementId: 'chart-courier-cohort',
            labels: ['New Courier', 'Experienced'],
            values: [data.delivery_partner.New.rate, data.delivery_partner.Experienced.rate],
            title: 'Courier Cohort Action %',
            colors: ['#8B5CF6', '#10B981']
        }
    ];

    chartConfigs.forEach(cfg => {
        // Destroy old chart instance to redraw cleanly
        if (state.charts[cfg.key]) {
            state.charts[cfg.key].destroy();
        }

        const ctx = document.getElementById(cfg.elementId).getContext('2d');
        state.charts[cfg.key] = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: cfg.labels,
                datasets: [{
                    data: cfg.values,
                    backgroundColor: cfg.colors,
                    borderColor: 'rgba(255,255,255,0.1)',
                    borderWidth: 1,
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100,
                        ticks: { color: '#94A3B8', font: { size: 10 } },
                        grid: { color: 'rgba(255, 255, 255, 0.05)' }
                    },
                    x: {
                        ticks: { color: '#94A3B8', font: { size: 9 } },
                        grid: { display: false }
                    }
                }
            }
        });
    });
}

// ==========================================================================
// Vis.js Graph Network rendering
// ==========================================================================
function drawNetworkGraph(trail) {
    const canvasContainer = document.getElementById('network-canvas');
    if (!canvasContainer) return;

    const nodesArray = [];
    const edgesArray = [];

    // Parse nodes and format visual appearances based on type
    trail.nodes.forEach(n => {
        const parts = n.split(':');
        const type = parts[0];
        const id = parts[1];
        
        let color = '#3B82F6'; // Default Blue
        let label = id;
        let shape = 'dot';
        let size = 16;
        let border = '#1E3A8A';

        if (type === 'Customer') {
            color = '#F59E0B'; // Amber
            border = '#78350F';
            label = `Customer:\n${id}`;
            size = 18;
        } else if (type === 'Seller') {
            color = '#3B82F6'; // Blue
            border = '#1E3A8A';
            label = `Merchant:\n${id}`;
            size = 20;
        } else if (type === 'Courier') {
            color = '#10B981'; // Emerald
            border = '#064E3B';
            label = `Courier:\n${id}`;
            size = 18;
        } else if (type === 'Device') {
            color = '#EF4444'; // Red
            border = '#7F1D1D';
            label = `Hardware:\n${id}`;
            shape = 'diamond';
        } else if (type === 'IP') {
            color = '#8B5CF6'; // Purple
            border = '#4C1D95';
            label = `IP:\n${id}`;
            shape = 'square';
        }

        nodesArray.push({
            id: n,
            label: label,
            color: { background: color, border: border, highlight: { background: color, border: '#fff' } },
            shape: shape,
            size: size,
            font: { color: '#F1F5F9', size: 11, face: 'Inter' },
            borderWidth: 2,
            shadow: { enabled: true, color: 'rgba(0,0,0,0.4)', size: 4, x: 2, y: 2 }
        });
    });

    // Parse edges
    trail.connections.forEach(conn => {
        edgesArray.push({
            from: conn.from,
            to: conn.to,
            label: conn.label,
            color: { color: 'rgba(255, 255, 255, 0.25)', highlight: '#fff' },
            font: { color: '#94A3B8', size: 9, face: 'Inter', strokeWidth: 0 },
            arrows: { to: { enabled: true, scaleFactor: 0.5 } },
            smooth: { type: 'curvedCW', roundness: 0.2 }
        });
    });

    const data = {
        nodes: new vis.DataSet(nodesArray),
        edges: new vis.DataSet(edgesArray)
    };

    const options = {
        physics: {
            stabilization: true,
            barnesHut: {
                gravitationalConstant: -2000,
                centralGravity: 0.3,
                springLength: 95
            }
        },
        interaction: {
            hover: true,
            dragNodes: true,
            zoomView: true
        }
    };

    state.network = new vis.Network(canvasContainer, data, options);
}

// ==========================================================================
// Actor Portal Simulator Logic
// ==========================================================================
async function loadActorSimulatorProfiles() {
    const type = document.getElementById('actor-sim-type').value;
    const select = document.getElementById('actor-sim-id');
    select.innerHTML = '';
    
    // In our seed database, we have fixed actor IDs.
    // Sellers: S01 to S10. Couriers: D01 to D05.
    let options = [];
    if (type === 'seller') {
        options = [
            { id: 'S01', name: 'Delhi Electro (Flagged)' },
            { id: 'S02', name: 'Mumbai Fashions (Flagged)' },
            { id: 'S03', name: 'Bangalore Books' },
            { id: 'S04', name: 'Chennai Spices' },
            { id: 'S05', name: 'Kolkata Craft' },
            { id: 'S06', name: 'Hyderabad Tech' }
        ];
    } else {
        options = [
            { id: 'D01', name: 'Ramesh Express (Flagged)' },
            { id: 'D02', name: 'Sita Courier' },
            { id: 'D03', name: 'Vikram Logistics' }
        ];
    }
    
    options.forEach(opt => {
        const option = document.createElement('option');
        option.value = opt.id;
        option.textContent = `[${opt.id}] ${opt.name}`;
        select.appendChild(option);
    });
    
    runActorSimulation();
}

async function runActorSimulation() {
    const type = document.getElementById('actor-sim-type').value;
    const id = document.getElementById('actor-sim-id').value;
    const workspace = document.getElementById('actor-sim-interface');
    
    if (!id) return;
    
    try {
        const res = await fetch(`${API_BASE}/api/actors/${type}/${id}`);
        if (!res.ok) throw new Error("Could not load simulator profile");
        const actor = await res.json();
        
        // Generate UI based on status
        let statusBadge = 'badge-success';
        if (actor.status === 'Suspended') statusBadge = 'badge-danger';
        else if (actor.status === 'Payout Hold') statusBadge = 'badge-warning';
        
        let restrictionAlert = '';
        let appealInterface = '';
        
        // Check if there is an active/investigated case for this actor
        const activeCase = actor.cases.find(c => c.status !== 'Cleared');
        
        if (activeCase && actor.status !== 'Active') {
            // Livelihood SLA warning
            const caseDate = new Date(activeCase.created_at);
            const slaExpiryDate = new Date(caseDate.getTime() + (48 * 60 * 60 * 1000)); // 48h SLA
            
            // Render Payout timer or Suspension notice
            const timerHtml = actor.status === 'Payout Hold' ? `
                <div class="timer-box">
                    <div>
                        <div class="timer-title"><i class="fa-solid fa-hourglass-start"></i> SLA Review Expiry</div>
                        <div class="timer-countdown" id="sla-countdown">Calculating...</div>
                    </div>
                </div>
            ` : `<div class="timer-box" style="background: rgba(239,68,68,0.1); border-color: rgba(239,68,68,0.2);">
                    <div class="timer-title" style="color: var(--color-danger);"><i class="fa-solid fa-triangle-exclamation"></i> Action Enforced</div>
                 </div>`;
                 
            restrictionAlert = `
                <div style="margin-top: 16px;">
                    <div class="evidence-box">
                        <h4 style="color: var(--color-danger); margin-bottom: 8px;"><i class="fa-solid fa-user-ninja"></i> Platform Guardrail Audit Details</h4>
                        <p><strong>Notice:</strong> Your account is currently placed on <strong>${actor.status}</strong> due to platform collusion heuristics matching security benchmarks.</p>
                        <p style="margin-top: 8px; font-style: italic;">"Evidence Summary: ${activeCase.evidence_summary}"</p>
                    </div>
                </div>
            `;
            
            // Check if appeal already exists
            const pendingAppeal = actor.appeals.find(app => app.status === 'Pending');
            
            if (pendingAppeal) {
                appealInterface = `
                    <div class="info-alert mt-4">
                        <p><i class="fa-solid fa-envelope-open-text text-blue"></i> <strong>Appeal Filed:</strong> An appeal justification was successfully routed to the investigator desk. Our review SLA requires human resolution in under 24 hours.</p>
                    </div>
                `;
            } else {
                appealInterface = `
                    <div class="card mt-4" style="background: rgba(0,0,0,0.1); border: 1px dashed var(--border-color)">
                        <div class="card-header">
                            <h4 style="font-size: 14px;"><i class="fa-solid fa-scale-balanced"></i> File Livelihood SLA Appeal</h4>
                        </div>
                        <form onsubmit="submitActorAppeal(event, '${activeCase.id}', '${type}', '${id}')">
                            <div class="form-group">
                                <label for="appeal-text">Provide explanation/evidence to clear flags:</label>
                                <textarea id="appeal-text" class="form-control" rows="3" placeholder="Explain why the shared login IP/Device or fast delivery scan is legitimate..." required></textarea>
                            </div>
                            <button type="submit" class="btn btn-primary w-100">
                                <i class="fa-solid fa-paper-plane"></i> File Appeal
                            </button>
                        </form>
                    </div>
                `;
            }
            
            // Start SLA Countdown clock
            startSlaCountdown(slaExpiryDate);
            
        } else {
            restrictionAlert = `
                <div class="info-alert mt-4" style="background: rgba(16, 185, 129, 0.08); border-color: rgba(16, 185, 129, 0.15)">
                    <p><i class="fa-solid fa-circle-check text-success"></i> <strong>Account Healthy:</strong> No active security restrictions or payout holds are placed on this account. All transactions are clearing standard checks.</p>
                </div>
            `;
        }

        workspace.innerHTML = `
            <div class="livelihood-header">
                <div class="actor-profile-desc">
                    <h3>${actor.name}</h3>
                    <span style="font-size: 12px; color: var(--text-secondary)">Actor ID: <code>${actor.id}</code> | Tenure: ${actor.tenure_months} months</span>
                </div>
                <div style="display: flex; align-items: center; gap: 16px;">
                    <span class="badge ${statusBadge}">${actor.status}</span>
                    ${activeCase && actor.status !== 'Active' ? actor.status === 'Payout Hold' ? `
                        <div class="timer-box">
                            <div>
                                <div class="timer-title"><i class="fa-solid fa-hourglass-start"></i> SLA Review Expiry</div>
                                <div class="timer-countdown" id="sla-countdown">--:--:--</div>
                            </div>
                        </div>
                    ` : '' : ''}
                </div>
            </div>
            
            <div class="profile-stats-row" style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 24px;">
                <div class="card" style="padding: 16px; background: rgba(0,0,0,0.15)">
                    <span style="font-size: 11px; color: var(--text-secondary)">RATING</span>
                    <h4 style="font-size: 20px;">${actor.rating ? actor.rating.toFixed(1) : '5.0'} / 5.0</h4>
                </div>
                <div class="card" style="padding: 16px; background: rgba(0,0,0,0.15)">
                    <span style="font-size: 11px; color: var(--text-secondary)">COHORT</span>
                    <h4 style="font-size: 16px;">${actor.size_tier || actor.cohort || 'Standard'}</h4>
                </div>
                <div class="card" style="padding: 16px; background: rgba(0,0,0,0.15)">
                    <span style="font-size: 11px; color: var(--text-secondary)">APPEALS LOGGED</span>
                    <h4 style="font-size: 20px;">${actor.appeals.length}</h4>
                </div>
            </div>

            ${restrictionAlert}
            ${appealInterface}
        `;
        
        // Re-trigger clock if timer box was injected
        if (activeCase && actor.status === 'Payout Hold') {
            const caseDate = new Date(activeCase.created_at);
            const slaExpiryDate = new Date(caseDate.getTime() + (48 * 60 * 60 * 1000));
            startSlaCountdown(slaExpiryDate);
        }
        
    } catch (err) {
        showToast(err.message, "error");
    }
}

// Submits appeal from simulator portal
async function submitActorAppeal(event, caseId, actorType, actorId) {
    event.preventDefault();
    const justification = document.getElementById('appeal-text').value;
    
    try {
        const res = await fetch(`${API_BASE}/api/appeals`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                case_id: caseId,
                actor_type: actorType === 'seller' ? 'Seller' : 'Delivery Partner',
                actor_id: actorId,
                justification
            })
        });
        
        if (!res.ok) throw new Error("Failed to file appeal");
        
        showToast("Appeal filed successfully! The investigator review SLA is active.", "success");
        runActorSimulation();
        fetchAppeals(); // refresh investigator screen
    } catch (err) {
        showToast(err.message, "error");
    }
}

// Livelihood Guardrail countdown clock
let countdownInterval = null;
function startSlaCountdown(expiryDate) {
    if (countdownInterval) clearInterval(countdownInterval);
    
    const clockEl = document.getElementById('sla-countdown');
    if (!clockEl) return;
    
    function updateClock() {
        const now = new Date();
        const diffMs = expiryDate.getTime() - now.getTime();
        
        if (diffMs <= 0) {
            clockEl.textContent = "00:00:00 (SLA BREACH)";
            clockEl.style.color = "var(--color-danger)";
            clearInterval(countdownInterval);
            return;
        }
        
        const hrs = String(Math.floor(diffMs / (1000 * 60 * 60))).padStart(2, '0');
        const mins = String(Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60))).padStart(2, '0');
        const secs = String(Math.floor((diffMs % (1000 * 60)) / 1000)).padStart(2, '0');
        
        clockEl.textContent = `${hrs}:${mins}:${secs}`;
    }
    
    updateClock();
    countdownInterval = setInterval(updateClock, 1000);
}

// ==========================================================================
// Toast Notification Utility
// ==========================================================================
function showToast(message, type = "info") {
    const container = document.getElementById('notification-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type === 'error' ? 'toast-error' : type === 'success' ? 'toast-success' : ''}`;
    
    let icon = '<i class="fa-solid fa-circle-info"></i>';
    if (type === 'error') icon = '<i class="fa-solid fa-circle-xmark"></i>';
    else if (type === 'success') icon = '<i class="fa-solid fa-circle-check"></i>';
    
    toast.innerHTML = `
        <div style="display: flex; align-items: center; gap: 10px;">
            ${icon}
            <span>${message}</span>
        </div>
        <button style="background: none; border: none; color: white; cursor: pointer; opacity: 0.5;" onclick="this.parentElement.remove()">
            <i class="fa-solid fa-xmark"></i>
        </button>
    `;
    
    container.appendChild(toast);
    
    // Auto-remove after 4 seconds
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s reverse forwards';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}
