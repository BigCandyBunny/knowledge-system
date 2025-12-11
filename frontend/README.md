# Phase 5: Frontend Visualization (Sigma.js)

**Status**: ✅ COMPLETE

## Overview

Browser-based visualization of document embeddings using Sigma.js with Graphology. Displays documents as nodes positioned by their UMAP 2D coordinates, with edges showing similarity connections.

## Quick Start

```bash
# Start the API server (serves frontend automatically)
uv run uvicorn api.main:app --reload --port 8001

# Open in browser
open http://127.0.0.1:8001
```

## Features

### Graph Visualization
- **WebGL rendering** via Sigma.js for smooth performance with 29K+ nodes
- **Automatic coordinate normalization** from UMAP output to screen space
- **Edge rendering** showing similarity connections between documents
- **Interactive zoom/pan** with mouse wheel and drag

### Node Interaction
- **Click node** → Opens sidebar with full document content
- **Hover node** → Highlights node and shows cursor pointer
- **Selected node** → Shows in green with highlighted neighbors
- **Neighbor nodes** → Shown in light blue when parent is selected

### Sidebar Details
- Document ID and coordinates
- Source URL (if available)
- Full document content
- List of 5 most similar documents
- Click neighbor to navigate to it

### Search
- Text search across document content
- Jumps to first matching node
- Zooms in on found document

### Stats Display
- Total node count
- Total edge count
- Updates on page load

### Zoom Controls
- `+` Zoom in
- `−` Zoom out
- `⟲` Reset view

## Files

```
frontend/
├── index.html    # Main HTML structure
├── styles.css    # Dark theme styling
├── app.js        # Sigma.js graph logic
└── README.md     # This file
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Browser                               │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌────────────────────┐  │
│  │   Header    │  │   Graph     │  │     Sidebar        │  │
│  │ (Search/    │  │ (Sigma.js   │  │ (Node details,     │  │
│  │  Stats)     │  │  Canvas)    │  │  neighbors)        │  │
│  └─────────────┘  └─────────────┘  └────────────────────┘  │
├─────────────────────────────────────────────────────────────┤
│                      app.js                                  │
│  • Fetch nodes/edges from API                               │
│  • Build Graphology graph                                   │
│  • Initialize Sigma renderer                                │
│  • Handle click/hover events                                │
│  • Update sidebar on selection                              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                           │
│  GET /api/nodes     → Paginated node list                   │
│  GET /api/nodes/:id → Single node + neighbors               │
│  GET /api/edges     → Edge list                             │
│  GET /api/stats     → Statistics                            │
│  GET /api/search    → Text search                           │
└─────────────────────────────────────────────────────────────┘
```

## Libraries Used

| Library | Version | Purpose |
|---------|---------|---------|
| [Graphology](https://graphology.github.io/) | 0.25.4 | Graph data structure |
| [Sigma.js](https://www.sigmajs.org/) | 2.4.0 | WebGL graph rendering |

Both loaded from CDN for simplicity.

## Customization

### Colors (in `styles.css`)
```css
:root {
    --primary-color: #4a90d9;     /* Main accent */
    --bg-color: #0d1117;          /* Background */
    --bg-secondary: #161b22;      /* Sidebar/header */
    --text-color: #e6edf3;        /* Main text */
    --text-muted: #8b949e;        /* Secondary text */
    --border-color: #30363d;      /* Borders */
    --success-color: #3fb950;     /* Selected node */
}
```

### Node Styling (in `app.js`)
```javascript
// Default node appearance
size: 3,
color: '#4a90d9',

// Selected node
color: '#3fb950',  // Green
size: 8,

// Hovered node
color: '#f0f6fc',  // White
size: 6,

// Neighbor of selected
color: '#58a6ff',  // Light blue
size: 5,
```

### Performance Settings (in `app.js`)
```javascript
// Sigma renderer settings
hideEdgesOnMove: true,      // Hide edges while panning
hideLabelsOnMove: true,     // Hide labels while panning
renderLabels: false,        // Disable labels (performance)
minCameraRatio: 0.1,        // Max zoom out
maxCameraRatio: 10,         // Max zoom in
```

## Performance Notes

- **29K nodes, 145K edges** renders smoothly with WebGL
- Labels are disabled by default for performance
- Edges hidden during camera movement
- Non-connected edges hidden when node selected

## Browser Support

Tested on:
- Chrome 120+
- Firefox 120+
- Safari 17+

Requires WebGL support.

## Troubleshooting

### Graph not loading
1. Check browser console for errors
2. Verify API is running: `curl http://127.0.0.1:8001/api/stats`
3. Check if coordinates exist: `GET /api/stats` should show `documents_with_coords > 0`

### Slow performance
1. Reduce node limit in `app.js`: `fetchNodes(10000)`
2. Filter edges by similarity: `fetchEdges()` with `min_similarity=0.8`

### Sidebar not showing
1. Ensure edges table has data (needed for neighbors)
2. Check network tab for failed `/api/nodes/:id` requests

## Next Steps

**Phase 6**: Testing & Validation
- Integration tests with real database
- Visual verification of clusters
- Performance benchmarking

**Phase 7**: Deployment
- Docker containerization
- Production CORS settings
- Caching headers for static files
