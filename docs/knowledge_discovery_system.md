# Knowledge Discovery System

> A comprehensive system for extracting, storing, and discovering insights from 4600+ documents using modern RAG techniques, knowledge graphs, and interactive visualization.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Technology Stack](#technology-stack)
3. [Graph Visualization Libraries](#graph-visualization-libraries)
4. [Database Schema](#database-schema)
5. [Project Structure](#project-structure)
6. [Implementation Phases](#implementation-phases)
7. [Key Components](#key-components)
8. [Insight Discovery Techniques](#insight-discovery-techniques)
9. [Getting Started](#getting-started)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              FLET UI (Desktop/Web)                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐  ┌───────────────────┐  │
│  │   Document   │  │    Search    │  │   Graph Explorer   │  │     Insights      │  │
│  │   Browser    │  │   Interface  │  │  (Sigma.js/WebView)│  │    Dashboard      │  │
│  └──────────────┘  └──────────────┘  └────────────────────┘  └───────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                            QUERY & RETRIEVAL LAYER                                  │
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────────────────┐ │
│  │   Hybrid Search    │  │    Graph Query     │  │     Multi-hop Reasoning        │ │
│  │  (Vector + FTS)    │  │   (SQL Traversal)  │  │   (LLM + Graph Traversal)      │ │
│  └────────────────────┘  └────────────────────┘  └────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                STORAGE LAYER                                        │
│  ┌────────────────────────────────────────────────────────────────────────────────┐ │
│  │                         pgvector-db (Port 5433)                                │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐│ │
│  │  │  Documents  │  │   Chunks    │  │  Entities   │  │     Relationships       ││ │
│  │  │ (metadata)  │  │(embeddings) │  │   (nodes)   │  │       (edges)           ││ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────────────┘│ │
│  └────────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────┘
                                        ▲
                                        │
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                            INGESTION PIPELINE                                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────────────────────┐   │
│  │   Loaders   │  │  Chunking   │  │  Embedding  │  │    Entity Extraction      │   │
│  │ MD/PDF/DOCX │  │  Semantic   │  │   OpenAI    │  │   (LLM-based NER +        │   │
│  │   /XLSX     │  │ + Overlap   │  │             │  │    Relation Extraction)   │   │
│  └─────────────┘  └─────────────┘  └─────────────┘  └───────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **UI Framework** | Flet | Cross-platform Python UI (Desktop/Web) |
| **Graph Visualization** | Sigma.js + Graphology | WebGL-accelerated interactive graph |
| **Database** | PostgreSQL + pgvector | Vector storage, full-text search, graph tables |
| **Embeddings** | OpenAI text-embedding-3-small | Document and entity embeddings |
| **LLM** | GPT-4o / GPT-4o-mini | Entity extraction, insight synthesis |
| **Document Processing** | PyMuPDF, python-docx, openpyxl | Multi-format document loading |
| **Graph Algorithms** | NetworkX | Community detection, centrality analysis |
| **Async Processing** | asyncio, asyncpg | Parallel document processing |

---

## Graph Visualization Libraries

### Detailed Comparison

| Library | Type | Pros | Cons | Best For |
|---------|------|------|------|----------|
| **Sigma.js** | JavaScript (WebGL) | ✅ Handles 100K+ nodes<br>✅ GPU-accelerated<br>✅ Great for large graphs<br>✅ Built-in ForceAtlas2 layout<br>✅ Smooth zoom/pan | ❌ Steeper learning curve<br>❌ Less built-in interactivity<br>❌ Requires graphology.js | Large knowledge graphs, production |
| **vis.js Network** | JavaScript (Canvas) | ✅ Easy to use<br>✅ Rich interactivity out-of-box<br>✅ Good documentation<br>✅ Physics simulation | ❌ Struggles >5K nodes<br>❌ Less customizable styling<br>❌ Can be slow with many edges | Quick prototypes, medium graphs |
| **Cytoscape.js** | JavaScript (Canvas) | ✅ Academic standard<br>✅ Extensive layout algorithms<br>✅ Plugin ecosystem<br>✅ Compound nodes support<br>✅ Great documentation | ❌ Verbose API<br>❌ Performance drops >10K nodes<br>❌ Heavier bundle size | Research, hierarchical graphs |
| **D3.js Force** | JavaScript (SVG/Canvas) | ✅ Ultimate flexibility<br>✅ Beautiful custom visuals<br>✅ Huge community<br>✅ Fine-grained control | ❌ Low-level, lots of code<br>❌ SVG slow for large graphs<br>❌ Steep learning curve | Custom visualizations, small graphs |
| **React Force Graph** | React (Three.js/2D) | ✅ 3D support<br>✅ React integration<br>✅ VR support<br>✅ Good performance | ❌ React dependency<br>❌ Less control than raw libs<br>❌ Limited layout options | React apps, 3D exploration |
| **Cosmograph** | JavaScript (WebGL) | ✅ Millions of nodes<br>✅ GPU-powered<br>✅ Modern API<br>✅ Real-time updates | ❌ Newer, smaller community<br>❌ Commercial features<br>❌ Less layout options | Massive graphs, analytics |
| **PyVis** | Python → HTML | ✅ Pure Python API<br>✅ Generates standalone HTML<br>✅ vis.js under hood<br>✅ Quick to implement | ❌ Not real-time interactive<br>❌ Limited customization<br>❌ Static output | Python-first, quick exports |
| **Plotly Network** | Python/JS | ✅ Integrates with Dash<br>✅ Easy Python API<br>✅ Good for data science | ❌ Basic graph features<br>❌ Not designed for graphs<br>❌ Limited interactivity | Data dashboards |

### Performance Comparison Matrix

| Library | Max Nodes | Max Edges | Render Tech | Memory Usage | Mobile Support |
|---------|-----------|-----------|-------------|--------------|----------------|
| **Sigma.js** | 100K+ | 500K+ | WebGL | Medium | Good |
| **Cytoscape.js** | 10K | 50K | Canvas | Medium-High | Good |
| **vis.js Network** | 5K | 10K | Canvas | Medium | Fair |
| **D3.js Force** | 1K | 5K | SVG/Canvas | Low-Medium | Good |
| **Cosmograph** | 1M+ | 10M+ | WebGL | High | Fair |
| **React Force Graph** | 50K | 100K | WebGL/Canvas | Medium | Good |

### Recommendation for This Project

**🏆 Primary Choice: Sigma.js + Graphology**

Given the requirements (4600+ documents, deep-dive navigation, knowledge graph with thousands of entities):

- **Scale**: Handles thousands of entities with smooth performance
- **WebGL**: GPU-accelerated rendering for responsive interaction
- **Deep-dive**: Excellent zoom, pan, and node expansion capabilities
- **Flet Integration**: Can embed via WebView component
- **Ecosystem**: Graphology provides powerful graph manipulation

**🥈 Alternative: Cytoscape.js**

Consider if you need:
- Complex hierarchical layouts
- More built-in analysis features
- Academic/research-style visualizations

---

## Sigma.js Implementation

### Graph Explorer HTML

```html
<!-- static/graph/index.html -->
<!DOCTYPE html>
<html>
<head>
    <title>Knowledge Graph Explorer</title>
    <style>
        body { margin: 0; overflow: hidden; font-family: 'JetBrains Mono', monospace; }
        #graph-container { width: 100vw; height: 100vh; background: #1a1a2e; }
        .node-tooltip {
            position: absolute;
            background: rgba(0,0,0,0.9);
            color: #fff;
            padding: 10px;
            border-radius: 8px;
            font-size: 12px;
            pointer-events: none;
            z-index: 1000;
        }
        .legend {
            position: absolute;
            top: 20px;
            right: 20px;
            background: rgba(0,0,0,0.8);
            padding: 15px;
            border-radius: 10px;
            color: #fff;
        }
        .legend-item { display: flex; align-items: center; margin: 5px 0; }
        .legend-color { width: 12px; height: 12px; border-radius: 50%; margin-right: 8px; }
    </style>
</head>
<body>
    <div id="graph-container"></div>
    <div class="legend">
        <h4 style="margin: 0 0 10px 0;">Entity Types</h4>
        <div class="legend-item"><div class="legend-color" style="background: #FF6B6B;"></div>Person</div>
        <div class="legend-item"><div class="legend-color" style="background: #4ECDC4;"></div>Concept</div>
        <div class="legend-item"><div class="legend-color" style="background: #45B7D1;"></div>Technology</div>
        <div class="legend-item"><div class="legend-color" style="background: #96CEB4;"></div>Company</div>
        <div class="legend-item"><div class="legend-color" style="background: #FFEAA7;"></div>Methodology</div>
        <div class="legend-item"><div class="legend-color" style="background: #DDA0DD;"></div>Tool</div>
    </div>
    <script type="module" src="graph.js"></script>
</body>
</html>
```

### Graph Logic

```javascript
// static/graph/graph.js
import Sigma from "sigma";
import Graph from "graphology";
import forceAtlas2 from "graphology-layout-forceatlas2";

const graph = new Graph();
let sigma = null;

// Color scheme by entity type
const entityColors = {
    'person': '#FF6B6B',
    'concept': '#4ECDC4',
    'technology': '#45B7D1',
    'company': '#96CEB4',
    'methodology': '#FFEAA7',
    'tool': '#DDA0DD',
    'default': '#888888'
};

// Initialize graph
async function initGraph() {
    const container = document.getElementById('graph-container');
    
    // Load initial data
    await loadGraph();
    
    // Apply force-directed layout
    forceAtlas2.assign(graph, { iterations: 100, settings: { gravity: 1 } });
    
    // Create Sigma instance
    sigma = new Sigma(graph, container, {
        renderLabels: true,
        labelRenderedSizeThreshold: 12,
        labelFont: 'JetBrains Mono',
        labelWeight: 'bold',
        defaultEdgeColor: '#555',
        defaultNodeColor: '#888'
    });
    
    // Click handler for deep-dive
    sigma.on('clickNode', async ({ node }) => {
        await expandNode(node);
    });
    
    // Hover handler for tooltip
    sigma.on('enterNode', ({ node }) => {
        showTooltip(node);
    });
    
    sigma.on('leaveNode', () => {
        hideTooltip();
    });
}

// Load graph data from API
async function loadGraph(centerEntityId = null) {
    const url = centerEntityId 
        ? `/api/graph?center=${centerEntityId}&depth=2`
        : '/api/graph';
    
    const response = await fetch(url);
    const data = await response.json();
    
    graph.clear();
    
    // Add nodes
    data.nodes.forEach(node => {
        graph.addNode(node.id, {
            label: node.name,
            size: Math.log(node.mention_count + 1) * 5 + 5,
            color: entityColors[node.type] || entityColors.default,
            type: node.type,
            x: Math.random() * 100,
            y: Math.random() * 100
        });
    });
    
    // Add edges
    data.edges.forEach(edge => {
        if (graph.hasNode(edge.source) && graph.hasNode(edge.target)) {
            graph.addEdge(edge.source, edge.target, {
                label: edge.relation,
                size: Math.max(1, edge.weight),
                color: '#555'
            });
        }
    });
}

// Expand node neighborhood (deep-dive)
async function expandNode(nodeId) {
    const response = await fetch(`/api/graph/neighbors/${nodeId}?depth=1`);
    const data = await response.json();
    
    const nodePos = {
        x: graph.getNodeAttribute(nodeId, 'x'),
        y: graph.getNodeAttribute(nodeId, 'y')
    };
    
    // Add new nodes near the clicked node
    data.nodes.forEach(node => {
        if (!graph.hasNode(node.id)) {
            graph.addNode(node.id, {
                label: node.name,
                size: Math.log(node.mention_count + 1) * 5 + 5,
                color: entityColors[node.type] || entityColors.default,
                type: node.type,
                x: nodePos.x + (Math.random() - 0.5) * 20,
                y: nodePos.y + (Math.random() - 0.5) * 20
            });
        }
    });
    
    // Add new edges
    data.edges.forEach(edge => {
        if (!graph.hasEdge(edge.source, edge.target) && 
            graph.hasNode(edge.source) && graph.hasNode(edge.target)) {
            graph.addEdge(edge.source, edge.target, {
                label: edge.relation,
                size: Math.max(1, edge.weight)
            });
        }
    });
    
    // Re-layout with new nodes
    forceAtlas2.assign(graph, { iterations: 50 });
    sigma.refresh();
}

// Focus on specific entity (called from Flet)
window.focusEntity = async function(entityId) {
    await loadGraph(entityId);
    forceAtlas2.assign(graph, { iterations: 100 });
    sigma.refresh();
    
    // Center camera on entity
    const nodePos = graph.getNodeAttribute(entityId, 'x');
    if (nodePos !== undefined) {
        sigma.getCamera().animate({ x: nodePos.x, y: nodePos.y, ratio: 0.5 });
    }
};

// Highlight nodes from search results
window.highlightNodes = function(nodeIds) {
    graph.forEachNode((node, attrs) => {
        if (nodeIds.includes(parseInt(node))) {
            graph.setNodeAttribute(node, 'highlighted', true);
            graph.setNodeAttribute(node, 'color', '#FFD700');
        } else {
            graph.setNodeAttribute(node, 'highlighted', false);
            graph.setNodeAttribute(node, 'color', entityColors[attrs.type] || entityColors.default);
        }
    });
    sigma.refresh();
};

// Tooltip functions
function showTooltip(nodeId) {
    const attrs = graph.getNodeAttributes(nodeId);
    const tooltip = document.createElement('div');
    tooltip.className = 'node-tooltip';
    tooltip.id = 'tooltip';
    tooltip.innerHTML = `
        <strong>${attrs.label}</strong><br>
        Type: ${attrs.type}<br>
        Connections: ${graph.degree(nodeId)}
    `;
    document.body.appendChild(tooltip);
    
    document.addEventListener('mousemove', moveTooltip);
}

function moveTooltip(e) {
    const tooltip = document.getElementById('tooltip');
    if (tooltip) {
        tooltip.style.left = (e.clientX + 15) + 'px';
        tooltip.style.top = (e.clientY + 15) + 'px';
    }
}

function hideTooltip() {
    const tooltip = document.getElementById('tooltip');
    if (tooltip) tooltip.remove();
    document.removeEventListener('mousemove', moveTooltip);
}

// Initialize on load
initGraph();
```

---

## Database Schema

```sql
-- ============================================
-- DOCUMENTS: Source files and metadata
-- ============================================
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    source_path TEXT NOT NULL,
    source_type TEXT NOT NULL,          -- 'medium', 'pdf', 'docx', 'xlsx'
    title TEXT,
    author TEXT,
    created_at TIMESTAMPTZ,
    metadata JSONB,                      -- Flexible metadata storage
    content_hash TEXT UNIQUE,            -- For deduplication
    processed_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- CHUNKS: Document segments with embeddings
-- ============================================
CREATE TABLE chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER,
    content TEXT NOT NULL,
    token_count INTEGER,
    embedding VECTOR(1536),              -- OpenAI embedding
    metadata JSONB,
    fts TSVECTOR GENERATED ALWAYS AS (to_tsvector('english', content)) STORED
);

-- ============================================
-- ENTITIES: Knowledge graph nodes
-- ============================================
CREATE TABLE entities (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    entity_type TEXT NOT NULL,           -- 'person', 'concept', 'technology', 'company', etc.
    description TEXT,
    embedding VECTOR(1536),              -- For semantic entity matching
    properties JSONB,
    mention_count INTEGER DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(name, entity_type)
);

-- ============================================
-- RELATIONSHIPS: Knowledge graph edges
-- ============================================
CREATE TABLE relationships (
    id SERIAL PRIMARY KEY,
    source_entity_id INTEGER REFERENCES entities(id) ON DELETE CASCADE,
    target_entity_id INTEGER REFERENCES entities(id) ON DELETE CASCADE,
    relation_type TEXT NOT NULL,         -- 'works_at', 'uses', 'influences', 'related_to'
    weight FLOAT DEFAULT 1.0,            -- Strength/frequency of relationship
    evidence_chunks INTEGER[],           -- Chunk IDs supporting this relationship
    properties JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(source_entity_id, target_entity_id, relation_type)
);

-- ============================================
-- ENTITY_MENTIONS: Links entities to chunks
-- ============================================
CREATE TABLE entity_mentions (
    id SERIAL PRIMARY KEY,
    entity_id INTEGER REFERENCES entities(id) ON DELETE CASCADE,
    chunk_id INTEGER REFERENCES chunks(id) ON DELETE CASCADE,
    start_pos INTEGER,
    end_pos INTEGER,
    confidence FLOAT
);

-- ============================================
-- INDEXES: Performance optimization
-- ============================================

-- Vector similarity search (HNSW for speed)
CREATE INDEX idx_chunks_embedding ON chunks 
    USING hnsw (embedding vector_cosine_ops) 
    WITH (m = 16, ef_construction = 64);

CREATE INDEX idx_entities_embedding ON entities 
    USING hnsw (embedding vector_cosine_ops);

-- Full-text search
CREATE INDEX idx_chunks_fts ON chunks USING GIN (fts);

-- Graph traversal
CREATE INDEX idx_relationships_source ON relationships(source_entity_id);
CREATE INDEX idx_relationships_target ON relationships(target_entity_id);
CREATE INDEX idx_relationships_type ON relationships(relation_type);

-- Entity lookup
CREATE INDEX idx_entities_type ON entities(entity_type);
CREATE INDEX idx_entities_name ON entities(name);
```

---

## Project Structure

```
dl-dev/src/knowledge-system/
├── README.md                          # This file
├── pyproject.toml                     # Dependencies
├── config.py                          # Configuration settings
├── main.py                            # Application entry point
│
├── ingestion/                         # Document processing pipeline
│   ├── __init__.py
│   ├── loaders/
│   │   ├── __init__.py
│   │   ├── base_loader.py            # Abstract base loader
│   │   ├── markdown_loader.py        # Medium stories (.md)
│   │   ├── pdf_loader.py             # PDF documents
│   │   ├── docx_loader.py            # Word documents
│   │   └── xlsx_loader.py            # Excel spreadsheets
│   ├── chunking.py                   # Semantic chunking strategies
│   ├── embeddings.py                 # Embedding generation
│   └── pipeline.py                   # Orchestration & batch processing
│
├── knowledge_graph/                   # Knowledge graph construction
│   ├── __init__.py
│   ├── entity_extractor.py           # LLM-based named entity recognition
│   ├── relation_extractor.py         # Relationship extraction
│   ├── entity_resolver.py            # Deduplication & merging
│   ├── graph_store.py                # PostgreSQL graph operations
│   └── graph_algorithms.py           # NetworkX analysis (communities, centrality)
│
├── retrieval/                         # Search & retrieval
│   ├── __init__.py
│   ├── hybrid_search.py              # Vector + full-text search
│   ├── graph_search.py               # Graph traversal queries
│   └── insight_engine.py             # Pattern discovery & synthesis
│
├── api/                               # Backend API (for graph viz)
│   ├── __init__.py
│   ├── server.py                     # FastAPI server
│   └── routes/
│       ├── graph.py                  # Graph data endpoints
│       ├── search.py                 # Search endpoints
│       └── documents.py              # Document endpoints
│
├── ui/                                # Flet UI application
│   ├── __init__.py
│   ├── app.py                        # Main Flet application
│   ├── theme.py                      # Custom styling
│   ├── components/
│   │   ├── __init__.py
│   │   ├── search_bar.py             # Search input component
│   │   ├── document_viewer.py        # Document display
│   │   ├── graph_webview.py          # Sigma.js WebView wrapper
│   │   ├── insight_card.py           # Insight display cards
│   │   └── entity_panel.py           # Entity details sidebar
│   └── pages/
│       ├── __init__.py
│       ├── home.py                   # Dashboard/overview
│       ├── search.py                 # Search interface
│       ├── explore.py                # Graph exploration
│       └── insights.py               # Insight discovery
│
└── static/                            # Static files for graph viz
    ├── graph/
    │   ├── index.html                # Sigma.js graph page
    │   ├── graph.js                  # Graph logic
    │   └── styles.css                # Graph styling
    └── assets/
        └── fonts/
```

---

## Implementation Phases

### Phase 1: Foundation (Week 1-2)
- [ ] Project setup and dependencies
- [ ] Database schema creation
- [ ] Document loaders (MD, PDF, DOCX, XLSX)
- [ ] Basic chunking strategy
- [ ] Embedding pipeline

### Phase 2: Knowledge Graph (Week 3-4)
- [ ] LLM-based entity extraction
- [ ] Relationship extraction
- [ ] Entity deduplication & resolution
- [ ] Graph storage in PostgreSQL
- [ ] Basic graph queries

### Phase 3: Retrieval & Search (Week 5-6)
- [ ] Hybrid search (vector + FTS)
- [ ] Graph-enhanced retrieval
- [ ] Multi-hop traversal
- [ ] Community detection
- [ ] Bridge concept identification

### Phase 4: Visualization (Week 7-8)
- [ ] Sigma.js graph setup
- [ ] FastAPI endpoints for graph data
- [ ] Deep-dive click interactions
- [ ] Node filtering by type
- [ ] Search-to-graph highlighting

### Phase 5: Flet UI (Week 9-10)
- [ ] Main application shell
- [ ] WebView graph integration
- [ ] Search interface
- [ ] Document viewer
- [ ] Insight dashboard

### Phase 6: Insight Engine (Week 11-12)
- [ ] Pattern discovery algorithms
- [ ] LLM synthesis of insights
- [ ] Temporal analysis
- [ ] Cross-domain connection detection
- [ ] Insight ranking & display

---

## Key Components

### 1. Entity Extraction (LLM-based)

```python
# knowledge_graph/entity_extractor.py

from openai import OpenAI
import json

EXTRACTION_PROMPT = """
Analyze this text and extract knowledge graph elements.

TEXT:
{text}

Extract:
1. ENTITIES: People, concepts, technologies, companies, methodologies, tools
2. RELATIONSHIPS: How entities relate (uses, influences, works_with, is_part_of)

Return JSON:
{{
    "entities": [
        {{"name": "...", "type": "person|concept|technology|company|methodology|tool", "description": "..."}}
    ],
    "relationships": [
        {{"source": "...", "target": "...", "type": "...", "description": "..."}}
    ]
}}
"""

class EntityExtractor:
    def __init__(self, client: OpenAI):
        self.client = client
    
    async def extract(self, text: str, chunk_id: int) -> dict:
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Extract knowledge graph entities and relationships."},
                {"role": "user", "content": EXTRACTION_PROMPT.format(text=text)}
            ],
            response_format={"type": "json_object"},
            temperature=0
        )
        result = json.loads(response.choices[0].message.content)
        result["chunk_id"] = chunk_id
        return result
```

### 2. Graph Store Operations

```python
# knowledge_graph/graph_store.py

import psycopg
from typing import List, Tuple

class GraphStore:
    def __init__(self, conn: psycopg.Connection):
        self.conn = conn
    
    async def get_neighborhood(self, entity_id: int, depth: int = 2) -> Tuple[List, List]:
        """Get entities within N hops of the given entity."""
        query = """
        WITH RECURSIVE neighborhood AS (
            -- Base case: the starting entity
            SELECT id, name, entity_type, mention_count, 0 as depth
            FROM entities WHERE id = %s
            
            UNION
            
            -- Recursive case: connected entities
            SELECT e.id, e.name, e.entity_type, e.mention_count, n.depth + 1
            FROM entities e
            JOIN relationships r ON (e.id = r.source_entity_id OR e.id = r.target_entity_id)
            JOIN neighborhood n ON (
                (r.source_entity_id = n.id AND e.id = r.target_entity_id) OR
                (r.target_entity_id = n.id AND e.id = r.source_entity_id)
            )
            WHERE n.depth < %s
        )
        SELECT DISTINCT id, name, entity_type, mention_count FROM neighborhood;
        """
        
        with self.conn.cursor() as cur:
            cur.execute(query, (entity_id, depth))
            nodes = cur.fetchall()
        
        # Get edges between these nodes
        node_ids = [n[0] for n in nodes]
        edges = await self.get_edges_between(node_ids)
        
        return nodes, edges
    
    async def get_edges_between(self, node_ids: List[int]) -> List:
        """Get all relationships between a set of nodes."""
        query = """
        SELECT source_entity_id, target_entity_id, relation_type, weight
        FROM relationships
        WHERE source_entity_id = ANY(%s) AND target_entity_id = ANY(%s)
        """
        with self.conn.cursor() as cur:
            cur.execute(query, (node_ids, node_ids))
            return cur.fetchall()
    
    async def upsert_entity(self, name: str, entity_type: str, description: str = None) -> int:
        """Insert or update an entity, returning its ID."""
        query = """
        INSERT INTO entities (name, entity_type, description)
        VALUES (%s, %s, %s)
        ON CONFLICT (name, entity_type) DO UPDATE SET
            mention_count = entities.mention_count + 1,
            description = COALESCE(EXCLUDED.description, entities.description)
        RETURNING id
        """
        with self.conn.cursor() as cur:
            cur.execute(query, (name, entity_type, description))
            return cur.fetchone()[0]
    
    async def add_relationship(self, source_id: int, target_id: int, 
                                relation_type: str, chunk_id: int) -> int:
        """Add or update a relationship between entities."""
        query = """
        INSERT INTO relationships (source_entity_id, target_entity_id, relation_type, evidence_chunks)
        VALUES (%s, %s, %s, ARRAY[%s])
        ON CONFLICT (source_entity_id, target_entity_id, relation_type) DO UPDATE SET
            weight = relationships.weight + 1,
            evidence_chunks = array_append(relationships.evidence_chunks, %s)
        RETURNING id
        """
        with self.conn.cursor() as cur:
            cur.execute(query, (source_id, target_id, relation_type, chunk_id, chunk_id))
            return cur.fetchone()[0]
```

### 3. Graph API Endpoints

```python
# api/routes/graph.py

from fastapi import APIRouter, Query
from typing import Optional

router = APIRouter(prefix="/api/graph")

@router.get("")
async def get_graph(
    center: Optional[int] = Query(None, description="Center entity ID"),
    depth: int = Query(2, description="Traversal depth"),
    entity_types: Optional[str] = Query(None, description="Filter by types (comma-separated)")
):
    """Get graph data for visualization."""
    if center:
        nodes, edges = await graph_store.get_neighborhood(center, depth)
    else:
        nodes, edges = await graph_store.get_top_entities(limit=100)
    
    # Filter by entity types if specified
    if entity_types:
        types = entity_types.split(',')
        nodes = [n for n in nodes if n['type'] in types]
    
    return {
        "nodes": [
            {"id": n[0], "name": n[1], "type": n[2], "mention_count": n[3]} 
            for n in nodes
        ],
        "edges": [
            {"source": e[0], "target": e[1], "relation": e[2], "weight": e[3]} 
            for e in edges
        ]
    }

@router.get("/neighbors/{entity_id}")
async def get_neighbors(entity_id: int, depth: int = 1):
    """Get immediate neighbors for deep-dive expansion."""
    nodes, edges = await graph_store.get_neighborhood(entity_id, depth)
    return {
        "nodes": [{"id": n[0], "name": n[1], "type": n[2], "mention_count": n[3]} for n in nodes],
        "edges": [{"source": e[0], "target": e[1], "relation": e[2], "weight": e[3]} for e in edges]
    }

@router.get("/path")
async def find_path(source: int, target: int, max_hops: int = 5):
    """Find shortest path between two entities."""
    path = await graph_store.shortest_path(source, target, max_hops)
    return {"path": path}

@router.get("/communities")
async def get_communities():
    """Get detected topic communities."""
    communities = await graph_algorithms.detect_communities()
    return {"communities": communities}

@router.get("/bridges")
async def get_bridge_concepts(limit: int = 20):
    """Get entities that bridge different topic clusters."""
    bridges = await graph_algorithms.find_bridge_concepts(limit)
    return {"bridges": bridges}
```

### 4. Flet WebView Integration

```python
# ui/components/graph_webview.py

import flet as ft

class GraphExplorer(ft.UserControl):
    """Interactive knowledge graph visualization using Sigma.js via WebView."""
    
    def __init__(self, on_entity_select=None):
        super().__init__()
        self.on_entity_select = on_entity_select
        self.webview = None
    
    def build(self):
        self.webview = ft.WebView(
            url="http://localhost:8080/static/graph/index.html",
            expand=True,
            on_page_ended=self._on_page_loaded
        )
        
        return ft.Container(
            content=ft.Column([
                self._build_toolbar(),
                ft.Container(
                    content=self.webview,
                    expand=True,
                    border_radius=10,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS
                )
            ]),
            expand=True
        )
    
    def _build_toolbar(self):
        return ft.Row([
            ft.IconButton(ft.Icons.REFRESH, on_click=self._reset_graph, tooltip="Reset view"),
            ft.IconButton(ft.Icons.ZOOM_IN, on_click=self._zoom_in, tooltip="Zoom in"),
            ft.IconButton(ft.Icons.ZOOM_OUT, on_click=self._zoom_out, tooltip="Zoom out"),
            ft.VerticalDivider(),
            ft.Dropdown(
                label="Filter by type",
                options=[
                    ft.dropdown.Option("all", "All types"),
                    ft.dropdown.Option("person", "Person"),
                    ft.dropdown.Option("concept", "Concept"),
                    ft.dropdown.Option("technology", "Technology"),
                    ft.dropdown.Option("company", "Company"),
                ],
                on_change=self._filter_by_type,
                width=150
            )
        ])
    
    def focus_entity(self, entity_id: int):
        """Navigate graph to focus on specific entity."""
        if self.webview:
            self.webview.run_javascript(f"focusEntity({entity_id})")
    
    def highlight_search_results(self, entity_ids: list):
        """Highlight entities matching search."""
        if self.webview:
            self.webview.run_javascript(f"highlightNodes({entity_ids})")
    
    def _reset_graph(self, e):
        if self.webview:
            self.webview.run_javascript("loadGraph()")
    
    def _zoom_in(self, e):
        if self.webview:
            self.webview.run_javascript("sigma.getCamera().animatedZoom()")
    
    def _zoom_out(self, e):
        if self.webview:
            self.webview.run_javascript("sigma.getCamera().animatedUnzoom()")
    
    def _filter_by_type(self, e):
        entity_type = e.control.value
        if self.webview:
            self.webview.run_javascript(f"filterByType('{entity_type}')")
```

### 5. Main Flet Application

```python
# ui/app.py

import flet as ft
from ui.pages import home, search, explore, insights
from ui.theme import create_theme

def main(page: ft.Page):
    page.title = "Knowledge Discovery System"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.theme = create_theme()
    
    # Navigation state
    current_page = ft.Container(expand=True)
    
    def navigate(index):
        pages = [
            home.create_view,
            search.create_view,
            explore.create_view,
            insights.create_view
        ]
        current_page.content = pages[index](page)
        page.update()
    
    # Navigation rail
    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=100,
        min_extended_width=200,
        destinations=[
            ft.NavigationRailDestination(
                icon=ft.Icons.DASHBOARD_OUTLINED,
                selected_icon=ft.Icons.DASHBOARD,
                label="Home"
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.SEARCH_OUTLINED,
                selected_icon=ft.Icons.SEARCH,
                label="Search"
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.HUB_OUTLINED,
                selected_icon=ft.Icons.HUB,
                label="Graph"
            ),
            ft.NavigationRailDestination(
                icon=ft.Icons.LIGHTBULB_OUTLINED,
                selected_icon=ft.Icons.LIGHTBULB,
                label="Insights"
            ),
        ],
        on_change=lambda e: navigate(e.control.selected_index)
    )
    
    page.add(
        ft.Row([
            rail,
            ft.VerticalDivider(width=1),
            current_page
        ], expand=True)
    )
    
    # Initialize with home page
    navigate(0)

if __name__ == "__main__":
    ft.app(target=main)
```

---

## Insight Discovery Techniques

| Technique | Purpose | Algorithm | Output |
|-----------|---------|-----------|--------|
| **Semantic Clustering** | Find document groups | HDBSCAN on embeddings | Topic clusters |
| **Bridge Detection** | Find connecting concepts | Betweenness centrality | Key linking entities |
| **Community Detection** | Identify topic clusters | Louvain algorithm | Entity communities |
| **Path Analysis** | Hidden connections | Shortest path + all paths | Connection chains |
| **Temporal Patterns** | Evolution of ideas | Time-series on doc dates | Trend analysis |
| **Cross-domain Links** | Unexpected connections | Entity co-occurrence | Novel associations |
| **Query Expansion** | Better retrieval | HyDE + Multi-query | Enhanced search |
| **Gap Analysis** | Missing connections | Graph complement | Research opportunities |

### Bridge Concept Discovery Example

```python
# retrieval/insight_engine.py

import networkx as nx
from collections import Counter

class InsightEngine:
    def __init__(self, graph_store, client):
        self.graph_store = graph_store
        self.client = client
    
    async def find_bridge_insights(self, topic_a: str, topic_b: str) -> dict:
        """Find concepts that bridge two seemingly unrelated topics."""
        
        # 1. Find entities related to each topic
        entities_a = await self.find_topic_entities(topic_a)
        entities_b = await self.find_topic_entities(topic_b)
        
        # 2. Load graph and find bridging nodes
        G = await self.load_networkx_graph()
        bridges = []
        
        for entity_a in entities_a[:10]:
            for entity_b in entities_b[:10]:
                try:
                    path = nx.shortest_path(G, entity_a['id'], entity_b['id'])
                    if len(path) > 2:  # Has intermediate nodes
                        bridges.extend(path[1:-1])  # Middle nodes are bridges
                except nx.NetworkXNoPath:
                    continue
        
        # 3. Rank bridges by frequency
        bridge_counts = Counter(bridges)
        top_bridges = bridge_counts.most_common(5)
        
        # 4. Get bridge entity details
        bridge_details = await self.get_entity_details([b[0] for b in top_bridges])
        
        # 5. Synthesize insight with LLM
        insight = await self.synthesize_bridge_insight(
            topic_a, topic_b, bridge_details
        )
        
        return {
            "topic_a": topic_a,
            "topic_b": topic_b,
            "bridges": bridge_details,
            "insight": insight
        }
    
    async def synthesize_bridge_insight(self, topic_a, topic_b, bridges):
        prompt = f"""
        I found these concepts that connect "{topic_a}" and "{topic_b}":
        
        {[b['name'] for b in bridges]}
        
        Explain:
        1. How these concepts bridge the two topics
        2. What non-obvious insights this connection reveals
        3. Potential applications or research directions this suggests
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        
        return response.choices[0].message.content
```

---

## Dependencies

Add to `pyproject.toml`:

```toml
[project]
name = "knowledge-system"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    # Core
    "openai>=2.8.1",
    "pgvector>=0.4.1",
    "psycopg[binary]>=3.1.0",
    "sqlalchemy>=2.0.44",
    "python-dotenv>=1.1.1",
    
    # Document Processing
    "pymupdf>=1.24.0",
    "python-docx>=1.1.0",
    "openpyxl>=3.1.0",
    "markdownify>=0.12.0",
    
    # Embeddings & NLP
    "tiktoken>=0.12.0",
    
    # Knowledge Graph
    "networkx>=3.2.0",
    
    # API Server
    "fastapi>=0.123.5",
    "uvicorn[standard]>=0.38.0",
    
    # UI
    "flet>=0.21.0",
    
    # Async
    "asyncpg>=0.29.0",
    "aiofiles>=23.2.0",
    "httpx>=0.27.0",
]
```

---

## Getting Started

```bash
# 1. Ensure pgvector-db is running (port 5433)
cd /home/leif/datalumina/genai-accelerator-labs/week-4/pgvector-setup/docker
docker compose up -d

# 2. Create database schema
psql -h localhost -p 5433 -U postgres -f schema.sql

# 3. Install dependencies
cd /home/leif/datalumina/dl-dev
uv sync

# 4. Run document ingestion
uv run python -m knowledge_system.ingestion.pipeline --source /path/to/documents

# 5. Start API server (for graph visualization)
uv run uvicorn knowledge_system.api.server:app --host 0.0.0.0 --port 8080

# 6. Launch Flet UI
uv run python -m knowledge_system.ui.app
```

---

## References

- [Sigma.js Documentation](https://www.sigmajs.org/)
- [Graphology API](https://graphology.github.io/)
- [pgvector](https://github.com/pgvector/pgvector)
- [Flet Documentation](https://flet.dev/)
- [NetworkX](https://networkx.org/)

