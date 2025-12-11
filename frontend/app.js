/**
 * Know-Sys Visualization Frontend
 * 
 * Uses Sigma.js with Graphology for graph visualization.
 */

// API Base URL - adjust if running on different port
const API_BASE = '';  // Empty for same-origin requests

// Global state
let graph = null;
let renderer = null;
let selectedNode = null;
let selectedEdge = null;
let hoveredNode = null;
let searchResults = new Set();  // Store search result node IDs
let previousEdgeData = null;  // Store edge data for "back" navigation

// DOM Elements
const graphContainer = document.getElementById('graph-container');
const sidebar = document.getElementById('sidebar');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingText = document.getElementById('loading-text');
const searchInput = document.getElementById('search-input');
const searchBtn = document.getElementById('search-btn');

// --- Initialization ---

async function init() {
    try {
        // Load stats first
        await loadStats();

        // Load and render graph
        loadingText.textContent = 'Loading nodes...';
        const nodes = await fetchNodes();

        loadingText.textContent = 'Loading edges...';
        const edges = await fetchEdges();

        loadingText.textContent = 'Rendering graph...';
        await renderGraph(nodes, edges);

        // Setup event handlers
        setupEventHandlers();

        // Hide loading overlay
        loadingOverlay.classList.add('hidden');

    } catch (error) {
        console.error('Initialization error:', error);
        loadingText.textContent = `Error: ${error.message}`;
    }
}

// --- API Calls ---

async function fetchNodes(limit = 30000) {
    const response = await fetch(`${API_BASE}/api/nodes?limit=${limit}&only_with_coords=true`);
    if (!response.ok) throw new Error('Failed to fetch nodes');
    const data = await response.json();
    return data.nodes;
}

async function fetchEdges(limit = 150000) {
    const response = await fetch(`${API_BASE}/api/edges?limit=${limit}`);
    if (!response.ok) throw new Error('Failed to fetch edges');
    const data = await response.json();
    return data.edges;
}

async function fetchNodeDetails(nodeId) {
    const response = await fetch(`${API_BASE}/api/nodes/${nodeId}?k_neighbors=5`);
    if (!response.ok) throw new Error('Failed to fetch node details');
    return await response.json();
}

async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        if (!response.ok) return;
        const stats = await response.json();

        document.getElementById('node-count').textContent =
            `${stats.coordinates.documents_with_coords.toLocaleString()} nodes`;
        document.getElementById('edge-count').textContent =
            `${stats.edges.total_edges.toLocaleString()} edges`;
    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

async function searchNodes(query, limit = 20) {
    const response = await fetch(`${API_BASE}/api/search?q=${encodeURIComponent(query)}&limit=${limit}`);
    if (!response.ok) throw new Error('Search failed');
    return await response.json();
}

// --- Graph Rendering ---

async function renderGraph(nodes, edges) {
    // Create graph instance
    graph = new graphology.Graph();

    // Calculate bounds for normalization
    let minX = Infinity, maxX = -Infinity;
    let minY = Infinity, maxY = -Infinity;

    nodes.forEach(node => {
        if (node.x !== null && node.y !== null) {
            minX = Math.min(minX, node.x);
            maxX = Math.max(maxX, node.x);
            minY = Math.min(minY, node.y);
            maxY = Math.max(maxY, node.y);
        }
    });

    const rangeX = maxX - minX || 1;
    const rangeY = maxY - minY || 1;
    const scale = 1000; // Scale factor for better visualization

    // Add nodes
    nodes.forEach(node => {
        if (node.x !== null && node.y !== null) {
            // Normalize coordinates to a reasonable range
            const x = ((node.x - minX) / rangeX - 0.5) * scale;
            const y = ((node.y - minY) / rangeY - 0.5) * scale;

            graph.addNode(node.id.toString(), {
                x: x,
                y: y,
                size: 3,
                color: '#4a90d9',
                label: `Doc ${node.id}`,
                snippet: node.content_snippet,
                originalX: node.x,
                originalY: node.y
            });
        }
    });

    // Add edges
    edges.forEach(edge => {
        const sourceId = edge.source_id.toString();
        const targetId = edge.target_id.toString();

        // Only add edge if both nodes exist
        if (graph.hasNode(sourceId) && graph.hasNode(targetId)) {
            try {
                graph.addEdge(sourceId, targetId, {
                    size: Math.max(1.5, edge.similarity_score * 3),  // Thicker edges for easier clicking
                    color: `rgba(74, 144, 217, ${edge.similarity_score * 0.4})`,
                    similarity: edge.similarity_score
                });
            } catch (e) {
                // Edge might already exist (ignore duplicates)
            }
        }
    });

    console.log(`Graph created: ${graph.order} nodes, ${graph.size} edges`);

    // Initialize Sigma renderer
    renderer = new Sigma(graph, graphContainer, {
        renderEdgeLabels: false,
        defaultNodeColor: '#4a90d9',
        defaultEdgeColor: 'rgba(74, 144, 217, 0.15)',
        labelFont: 'Arial',
        labelSize: 12,
        labelWeight: 'normal',
        labelColor: { color: '#e6edf3' },
        minCameraRatio: 0.1,
        maxCameraRatio: 10,
        // Performance settings for large graphs
        hideEdgesOnMove: true,
        hideLabelsOnMove: true,
        renderLabels: false,  // Disable labels for performance with many nodes
        // Enable edge events (Sigma.js v2 specific settings)
        enableEdgeClickEvents: true,
        enableEdgeWheelEvents: false,
        enableEdgeHoverEvents: true,
    });

    // Set node reducer for highlighting
    renderer.setSetting('nodeReducer', (node, data) => {
        const res = { ...data };

        // Search results highlighting (highest priority visual)
        const isSearchResult = searchResults.has(node);

        // Check if this node is part of the current edge connection
        let isEdgeNode = false;
        let prevSourceId = null;
        let prevTargetId = null;
        if (previousEdgeData) {
            prevSourceId = previousEdgeData.sourceNode.id.toString();
            prevTargetId = previousEdgeData.targetNode.id.toString();
            isEdgeNode = (node === prevSourceId || node === prevTargetId);
        }

        // When viewing from edge context, only show the two connected nodes
        if (selectedNode && previousEdgeData) {
            if (selectedNode === node) {
                res.color = '#3fb950';  // Green for selected
                res.size = 8;
                res.zIndex = 2;
            } else if (isEdgeNode) {
                res.color = '#f59e0b';  // Orange for the other edge node
                res.size = 6;
                res.zIndex = 1;
            } else {
                // Dim all other nodes
                res.color = 'rgba(74, 144, 217, 0.15)';
                res.size = 2;
            }
            return res;
        }

        if (selectedNode === node) {
            res.color = '#3fb950';  // Green for selected
            res.size = 8;
            res.zIndex = 2;
        } else if (isSearchResult) {
            res.color = '#f59e0b';  // Orange for search results
            res.size = 6;
            res.zIndex = 1;
        } else if (hoveredNode === node) {
            res.color = '#f0f6fc';  // White for hovered
            res.size = 6;
            res.zIndex = 1;
        } else if (selectedNode && graph.hasNode(selectedNode) && graph.areNeighbors(selectedNode, node)) {
            res.color = '#58a6ff';  // Light blue for neighbors of selected
            res.size = 5;
        } else if (searchResults.size > 0 && !isSearchResult) {
            // Dim non-matching nodes when search is active
            res.color = 'rgba(74, 144, 217, 0.3)';
            res.size = 2;
        }

        return res;
    });

    // Set edge reducer for highlighting
    renderer.setSetting('edgeReducer', (edge, data) => {
        const res = { ...data };
        const [source, target] = graph.extremities(edge);

        // Highlight selected edge
        if (selectedEdge === edge) {
            res.color = '#3fb950';  // Green for selected edge
            res.size = 4;
            res.zIndex = 2;
            return res;
        }

        // When viewing a node from an edge, show only the connection edge
        if (selectedNode && previousEdgeData) {
            const prevSourceId = previousEdgeData.sourceNode.id.toString();
            const prevTargetId = previousEdgeData.targetNode.id.toString();

            // Show the original edge connection (green)
            if ((source === prevSourceId && target === prevTargetId) ||
                (source === prevTargetId && target === prevSourceId)) {
                res.color = '#3fb950';  // Green for the connection edge
                res.size = 3;
                res.zIndex = 1;
                return res;
            }

            // Hide all other edges when viewing from edge context
            res.hidden = true;
            return res;
        }

        if (selectedNode) {
            // When a node is selected directly, show only its edges
            if (source === selectedNode || target === selectedNode) {
                res.color = 'rgba(88, 166, 255, 0.6)';
                res.size = 2;
            } else {
                res.hidden = true;
            }
        } else if (searchResults.size > 0) {
            // When search is active, highlight edges between search results
            const sourceInResults = searchResults.has(source);
            const targetInResults = searchResults.has(target);

            if (sourceInResults && targetInResults) {
                res.color = 'rgba(245, 158, 11, 0.7)';  // Orange for edges between results
                res.size = 2;
            } else if (sourceInResults || targetInResults) {
                res.color = 'rgba(245, 158, 11, 0.3)';  // Faded orange for edges to results
                res.size = 1;
            } else {
                res.hidden = true;  // Hide edges not involving search results
            }
        }

        return res;
    });
}

// --- Event Handlers ---

function setupEventHandlers() {
    // Node click
    renderer.on('clickNode', async ({ node }) => {
        selectedEdge = null;
        selectNode(node);
    });

    // Edge click
    renderer.on('clickEdge', async ({ edge }) => {
        console.log('Edge clicked:', edge);
        selectEdge(edge);
    });

    // Edge hover
    renderer.on('enterEdge', ({ edge }) => {
        console.log('Edge hover:', edge);
        graphContainer.style.cursor = 'pointer';
    });

    renderer.on('leaveEdge', () => {
        graphContainer.style.cursor = 'default';
    });

    // Node hover
    renderer.on('enterNode', ({ node }) => {
        hoveredNode = node;
        graphContainer.style.cursor = 'pointer';
        renderer.refresh();
    });

    renderer.on('leaveNode', () => {
        hoveredNode = null;
        graphContainer.style.cursor = 'default';
        renderer.refresh();
    });

    // Click on empty space to deselect
    renderer.on('clickStage', () => {
        deselectNode();
    });

    // Close sidebar button
    document.getElementById('close-sidebar').addEventListener('click', () => {
        deselectNode();
    });

    // Back to edge button
    document.getElementById('back-to-edge-btn').addEventListener('click', () => {
        if (previousEdgeData) {
            goBackToEdge();
        }
    });

    // Search
    searchBtn.addEventListener('click', performSearch);
    searchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') performSearch();
    });

    // Clear search
    document.getElementById('clear-search-btn').addEventListener('click', clearSearch);
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            clearSearch();
            deselectNode();
        }
    });

    // Zoom controls
    document.getElementById('zoom-in').addEventListener('click', () => {
        const camera = renderer.getCamera();
        camera.animatedZoom({ duration: 200 });
    });

    document.getElementById('zoom-out').addEventListener('click', () => {
        const camera = renderer.getCamera();
        camera.animatedUnzoom({ duration: 200 });
    });

    document.getElementById('zoom-reset').addEventListener('click', () => {
        const camera = renderer.getCamera();
        camera.animatedReset({ duration: 300 });
    });
}

// --- Node Selection ---

async function selectNode(nodeId, fromEdge = false) {
    selectedNode = nodeId;
    selectedEdge = null;

    // Show sidebar with node details
    sidebar.classList.remove('hidden');
    document.getElementById('node-details').classList.remove('hidden');
    document.getElementById('edge-details').classList.add('hidden');

    // Show/hide back button based on whether we came from edge view
    const backButton = document.getElementById('back-to-edge');
    if (fromEdge && previousEdgeData) {
        backButton.classList.remove('hidden');
    } else {
        backButton.classList.add('hidden');
        previousEdgeData = null;  // Clear stored edge if direct node click
    }

    // Refresh the graph to update highlighting
    // Use requestAnimationFrame to prevent rendering issues
    requestAnimationFrame(() => {
        renderer.refresh();
    });

    // Load node details
    try {
        const details = await fetchNodeDetails(nodeId);
        displayNodeDetails(details);
    } catch (error) {
        console.error('Failed to load node details:', error);
        document.getElementById('content-text').textContent = 'Failed to load details.';
    }
}

async function selectEdge(edgeId) {
    selectedEdge = edgeId;
    selectedNode = null;
    previousEdgeData = null;  // Clear previous when selecting new edge

    // Show sidebar with edge details
    sidebar.classList.remove('hidden');
    document.getElementById('node-details').classList.add('hidden');
    document.getElementById('edge-details').classList.remove('hidden');

    // Refresh after a frame to prevent rendering issues
    requestAnimationFrame(() => {
        renderer.refresh();
    });

    // Get edge endpoints
    const [sourceId, targetId] = graph.extremities(edgeId);
    const edgeAttrs = graph.getEdgeAttributes(edgeId);

    // Fetch both node details
    try {
        const [sourceDetails, targetDetails] = await Promise.all([
            fetchNodeDetails(sourceId),
            fetchNodeDetails(targetId)
        ]);
        displayEdgeDetails(sourceDetails, targetDetails, edgeAttrs.similarity);
    } catch (error) {
        console.error('Failed to load edge details:', error);
    }
}

function deselectNode() {
    selectedNode = null;
    selectedEdge = null;
    previousEdgeData = null;
    sidebar.classList.add('hidden');
    document.getElementById('back-to-edge').classList.add('hidden');
    renderer.refresh();
}

function goBackToEdge() {
    if (!previousEdgeData) return;

    // Clear node selection
    selectedNode = null;

    // Show edge details panel
    document.getElementById('node-details').classList.add('hidden');
    document.getElementById('edge-details').classList.remove('hidden');

    // Re-display the edge details
    displayEdgeDetails(
        previousEdgeData.sourceNode,
        previousEdgeData.targetNode,
        previousEdgeData.similarity
    );

    // Refresh after a frame to prevent rendering issues
    requestAnimationFrame(() => {
        renderer.refresh();
    });
}

function displayNodeDetails(node) {
    // Parse source info
    const sourceInfo = parseSourceInfo(node.source);

    // Set title
    if (sourceInfo.title) {
        document.getElementById('node-title').textContent = sourceInfo.title;
    } else {
        document.getElementById('node-title').textContent = `Document #${node.id}`;
    }

    document.getElementById('node-x').textContent = node.x?.toFixed(4) || '-';
    document.getElementById('node-y').textContent = node.y?.toFixed(4) || '-';

    // Source URL (Medium link)
    const sourceUrlEl = document.getElementById('node-source-url');
    if (sourceInfo.url) {
        sourceUrlEl.innerHTML = `
            <span class="label">🌐 Original URL</span>
            <a href="${sourceInfo.url}" target="_blank">${sourceInfo.url}</a>
        `;
    } else {
        sourceUrlEl.innerHTML = '';
    }

    // Source Path (local file)
    const sourcePathEl = document.getElementById('node-source-path');
    if (sourceInfo.path) {
        // Extract just the filename for display
        const filename = sourceInfo.path.split('/').pop();
        sourcePathEl.innerHTML = `
            <span class="label">📁 Local File</span>
            <span class="path" title="${sourceInfo.path}">${filename}</span>
        `;
    } else {
        sourcePathEl.innerHTML = '';
    }

    // Content
    const contentText = node.content || 'No content available.';
    document.getElementById('content-text').textContent = contentText;

    // Setup copy button
    const copyBtn = document.getElementById('copy-content-btn');
    copyBtn.onclick = () => copyToClipboard(contentText, copyBtn);

    // Neighbors
    const neighborsList = document.getElementById('neighbors-list');
    neighborsList.innerHTML = '';

    if (node.neighbors && node.neighbors.length > 0) {
        node.neighbors.forEach(neighbor => {
            const li = document.createElement('li');

            // Build contrast keywords HTML
            let contrastHtml = '';
            if (neighbor.your_keywords?.length || neighbor.their_keywords?.length) {
                contrastHtml = `<div class="keyword-contrast">`;
                if (neighbor.your_keywords?.length) {
                    contrastHtml += `<span class="your-keywords" title="Keywords unique to current doc">📄 ${neighbor.your_keywords.join(', ')}</span>`;
                }
                if (neighbor.their_keywords?.length) {
                    contrastHtml += `<span class="their-keywords" title="Keywords unique to neighbor">🔗 ${neighbor.their_keywords.join(', ')}</span>`;
                }
                contrastHtml += `</div>`;
            }

            li.innerHTML = `
                <span class="neighbor-similarity">${(neighbor.similarity * 100).toFixed(1)}% similar</span>
                ${contrastHtml}
                <div class="neighbor-snippet">${escapeHtml(neighbor.content_snippet)}</div>
            `;
            li.addEventListener('click', () => {
                const neighborId = neighbor.id.toString();
                // Zoom to neighbor first
                const nodeData = graph.getNodeAttributes(neighborId);
                if (nodeData) {
                    renderer.getCamera().animate(
                        { x: nodeData.x, y: nodeData.y, ratio: 0.5 },
                        { duration: 500, easing: 'quadraticInOut' }
                    );
                }
                // Select after short delay
                setTimeout(() => selectNode(neighborId), 100);
            });
            neighborsList.appendChild(li);
        });
    } else {
        neighborsList.innerHTML = '<li style="color: var(--text-muted);">No similar documents found.</li>';
    }
}

// --- Search ---

async function performSearch() {
    const query = searchInput.value.trim();

    // Clear search if empty query
    if (!query) {
        clearSearch();
        return;
    }

    try {
        // Request more results to show connections
        const results = await searchNodes(query, 50);

        if (results.count === 0) {
            alert('No results found.');
            clearSearch();
            return;
        }

        // Clear previous selection
        selectedNode = null;

        // Store all matching node IDs
        searchResults.clear();
        let firstNodeId = null;
        let firstNodeAttrs = null;

        for (const result of results.results) {
            const nodeId = result.id.toString();
            if (graph.hasNode(nodeId)) {
                searchResults.add(nodeId);
                if (!firstNodeId) {
                    firstNodeId = nodeId;
                    firstNodeAttrs = graph.getNodeAttributes(nodeId);
                }
            }
        }

        // Refresh to show highlighted nodes
        renderer.refresh();

        // Show search results summary
        console.log(`Found ${searchResults.size} matching nodes for "${query}"`);

        if (searchResults.size === 0) {
            alert('Found results but nodes not in current view. Try refreshing.');
            return;
        }

        // If only one result, select it directly
        if (searchResults.size === 1 && firstNodeId) {
            selectNode(firstNodeId);
        }

        // Zoom to show all results, or center on first if spread out
        if (firstNodeAttrs) {
            const camera = renderer.getCamera();
            camera.animate(
                {
                    x: firstNodeAttrs.x,
                    y: firstNodeAttrs.y,
                    ratio: 0.8  // Zoom out a bit to show connections
                },
                {
                    duration: 600,
                    easing: 'quadraticInOut'
                }
            );
        }

    } catch (error) {
        console.error('Search error:', error);
        alert('Search failed. Please try again.');
    }
}

function clearSearch() {
    searchResults.clear();
    searchInput.value = '';
    renderer.refresh();
}

async function displayEdgeDetails(sourceNode, targetNode, similarity) {
    // Show similarity score
    const simPercent = ((similarity || 0) * 100).toFixed(1);
    document.querySelector('#edge-similarity .similarity-score').textContent = `${simPercent}% similar`;

    // Parse source info for both nodes
    const sourceInfo = parseSourceInfo(sourceNode.source);
    const targetInfo = parseSourceInfo(targetNode.source);

    // Get contrasting keywords by fetching from API
    // (The neighbor data already has this, but we need to compute for arbitrary edge)
    const sourceKeywords = extractKeywordsClient(sourceNode.content);
    const targetKeywords = extractKeywordsClient(targetNode.content);

    // Find unique keywords
    const sourceUnique = sourceKeywords.filter(k => !targetKeywords.includes(k)).slice(0, 5);
    const targetUnique = targetKeywords.filter(k => !sourceKeywords.includes(k)).slice(0, 5);

    // Display source node
    const sourceEl = document.getElementById('edge-node-source');
    sourceEl.querySelector('.edge-node-title').textContent = sourceInfo.title || `Document #${sourceNode.id}`;
    sourceEl.querySelector('.edge-node-keywords').innerHTML = sourceUnique.map(k =>
        `<span class="keyword">${escapeHtml(k)}</span>`
    ).join('');
    sourceEl.querySelector('.edge-node-snippet').textContent = truncateText(sourceNode.content, 150);

    // Display target node
    const targetEl = document.getElementById('edge-node-target');
    targetEl.querySelector('.edge-node-title').textContent = targetInfo.title || `Document #${targetNode.id}`;
    targetEl.querySelector('.edge-node-keywords').innerHTML = targetUnique.map(k =>
        `<span class="keyword">${escapeHtml(k)}</span>`
    ).join('');
    targetEl.querySelector('.edge-node-snippet').textContent = truncateText(targetNode.content, 150);

    // Store edge data for back navigation
    previousEdgeData = {
        sourceNode,
        targetNode,
        similarity
    };

    // Setup navigation buttons - just select the node, don't animate camera
    document.getElementById('goto-source-btn').onclick = () => {
        selectNode(sourceNode.id.toString(), true);  // fromEdge = true
    };

    document.getElementById('goto-target-btn').onclick = () => {
        selectNode(targetNode.id.toString(), true);  // fromEdge = true
    };
}

function extractKeywordsClient(text) {
    // Simple client-side keyword extraction
    if (!text) return [];

    const stopwords = new Set([
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
        'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been', 'be', 'have',
        'has', 'had', 'this', 'that', 'these', 'those', 'it', 'its', 'you', 'your',
        'we', 'they', 'what', 'which', 'who', 'will', 'would', 'could', 'should',
        'can', 'may', 'might', 'must', 'about', 'into', 'through', 'during',
        'before', 'after', 'above', 'below', 'between', 'http', 'https', 'www', 'com'
    ]);

    // Extract words 4+ chars
    const words = text.toLowerCase().match(/\b[a-z]{4,}\b/g) || [];

    // Count frequencies
    const freq = {};
    words.forEach(w => {
        if (!stopwords.has(w)) {
            freq[w] = (freq[w] || 0) + 1;
        }
    });

    // Sort by frequency and return top 10
    return Object.entries(freq)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10)
        .map(([word]) => word);
}

function truncateText(text, maxLength) {
    if (!text) return '';
    if (text.length <= maxLength) return text;
    return text.slice(0, maxLength - 3) + '...';
}

// --- Utilities ---

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function parseSourceInfo(source) {
    const info = { title: null, url: null, path: null };
    if (!source) return info;

    // Parse format: "title:...|url:...|path:..."
    const parts = source.split('|');
    for (const part of parts) {
        if (part.startsWith('title:')) {
            info.title = part.substring(6);
        } else if (part.startsWith('url:')) {
            info.url = part.substring(4);
        } else if (part.startsWith('path:')) {
            info.path = part.substring(5);
        }
    }
    return info;
}

function copyToClipboard(text, button) {
    navigator.clipboard.writeText(text).then(() => {
        // Visual feedback
        const originalText = button.textContent;
        button.textContent = '✓ Copied!';
        button.classList.add('copied');

        setTimeout(() => {
            button.textContent = originalText;
            button.classList.remove('copied');
        }, 2000);
    }).catch(err => {
        console.error('Failed to copy:', err);
        alert('Failed to copy to clipboard');
    });
}

// --- Start ---

document.addEventListener('DOMContentLoaded', init);
