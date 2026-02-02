# LLM-Powered Catalogue Studio - Architecture & Roadmap
> Transforming Catalogue Studio into an AI-first document intelligence platform

---

## 1. Vision

Add **AI superpowers** to the existing pipeline:
- **Auto-analyze** uploaded PDFs and Excel files to understand structure
- **Smart field mapping** between data sources and templates
- **AI-generated layouts** based on content type
- **Natural language editing** ("make the prices bigger", "add a watermark")

---

## 2. Proposed Architecture

```mermaid
flowchart TB
    subgraph Input["User Input"]
        PDF[PDF Upload]
        Excel[Excel/CSV]
        Prompt[Natural Language]
    end

    subgraph AI["AI Layer (New)"]
        DocAI[Document Analyzer]
        FieldMapper[Smart Field Mapper]
        LayoutGen[Layout Generator]
        NLEditor[NL Command Parser]
    end

    subgraph LLM["LLM Backend"]
        Gemini[Google Gemini]
        OpenAI[OpenAI GPT-4]
        Local[Local LLM - Ollama]
    end

    subgraph Existing["Existing Pipeline"]
        Parser[PDF Parser]
        Templates[Template Engine]
        Editor[Canvas Editor]
        Composer[PDF Composer]
    end

    PDF --> DocAI
    Excel --> DocAI
    Prompt --> NLEditor

    DocAI --> LLM
    FieldMapper --> LLM
    LayoutGen --> LLM
    NLEditor --> LLM

    DocAI --> Parser
    FieldMapper --> Templates
    LayoutGen --> Templates
    NLEditor --> Editor

    Parser --> Editor
    Templates --> Editor
    Editor --> Composer
```

---

## 3. Key AI Features

### 3.1 Document Intelligence
| Feature | Description | LLM Use |
|---------|-------------|---------|
| **PDF Structure Detection** | Identify headers, tables, product cards, prices | Vision model analyzes page images |
| **Excel Schema Understanding** | Auto-detect column meanings (SAP Code, Price, Category) | Text model + few-shot prompting |
| **Data Quality Check** | Flag missing images, inconsistent pricing, duplicates | Structured output validation |

### 3.2 Smart Field Mapping
| Feature | Description |
|---------|-------------|
| **Auto-map columns** | "MRP (ROI)" → `price_field` in template |
| **Fuzzy matching** | Handle typos: "Catgory" → Category |
| **Suggest missing fields** | "Template needs 'Description' but Excel has none" |

### 3.3 AI Layout Generation
| Feature | Description |
|---------|-------------|
| **Content-aware layouts** | More images → gallery style; more specs → table style |
| **Brand consistency** | Learn from uploaded examples |
| **Multi-template suggestions** | Generate 3 layout options to choose from |

### 3.4 Natural Language Editing
| Command Example | Action |
|-----------------|--------|
| "Make all prices red and bold" | Batch style update |
| "Add company logo to top-right of every page" | Insert + position |
| "Resize all product images to 150x150" | Bulk resize |
| "Remove pages without images" | Conditional delete |

---

## 4. LLM Provider Comparison

### 4.1 Recommended: Google Gemini

| Aspect | Details |
|--------|---------|
| **Model** | Gemini 1.5 Pro / Flash |
| **Strengths** | Native vision, 1M token context, GCP integration |
| **Pricing** | ~$0.00025/1K input tokens (Flash) |
| **Best For** | PDF image analysis, long Excel processing |
| **API** | `google-generativeai` Python SDK |

### 4.2 Alternative: OpenAI GPT-4

| Aspect | Details |
|--------|---------|
| **Model** | GPT-4o / GPT-4 Turbo |
| **Strengths** | Best instruction following, structured outputs |
| **Pricing** | ~$0.01/1K input tokens |
| **Best For** | Complex field mapping, NL command parsing |
| **API** | `openai` Python SDK |

### 4.3 Self-Hosted: Ollama + Open Models

| Aspect | Details |
|--------|---------|
| **Models** | Llama 3, Mistral, Phi-3, LLaVA (vision) |
| **Strengths** | No API costs, data privacy, offline |
| **Pricing** | $0 (compute costs only) |
| **Best For** | Sensitive data, high-volume processing |
| **Setup** | `ollama pull llama3` |

### 4.4 Cost Comparison (1000 catalogues/month)

| Provider | Est. Monthly Cost | Notes |
|----------|-------------------|-------|
| Gemini Flash | ~$5-15 | Best value |
| OpenAI GPT-4o | ~$50-100 | Higher accuracy |
| Ollama (self-hosted) | $0 + GPU | M1 Mac or RTX 3080+ |

---

## 5. Design Tools Enhancement

### 5.1 Template Library System

```
templates/
├── categories/
│   ├── product-catalogue/
│   ├── price-list/
│   ├── lookbook/
│   └── spec-sheet/
├── layouts/
│   ├── grid-2x3.json
│   ├── hero-feature.json
│   └── comparison-table.json
└── components/
    ├── product-card.json
    ├── price-badge.json
    └── feature-list.json
```

### 5.2 Recommended Design Tool Integrations

| Tool | Type | Integration | License |
|------|------|-------------|---------|
| **Fabric.js** | Canvas Library | Replace/augment Konva | MIT |
| **React-PDF** | PDF Viewer | In-browser preview | MIT |
| **Paged.js** | CSS-to-PDF | High-fidelity print | MIT |
| **Canva API** | External | Import Canva designs | Commercial |
| **Figma API** | External | Import Figma frames | Free tier |

### 5.3 New Editor Features

| Feature | Description | Priority |
|---------|-------------|----------|
| **Snap-to-grid** | Align elements precisely | High |
| **Smart guides** | Show alignment lines | High |
| **Component library** | Reusable design blocks | Medium |
| **Style presets** | Save/apply color schemes | Medium |
| **Undo/Redo stack** | History with 50+ states | High |
| **Keyboard shortcuts** | Pro-level editing speed | Medium |
| **Layers panel** | Z-index management | Low |

---

## 6. Implementation Phases

### Phase 1: AI Document Analyzer (2-3 weeks)
- [ ] Add Gemini API integration
- [ ] PDF page → image → Gemini Vision for structure detection
- [ ] Excel column classification with few-shot prompts
- [ ] Return structured JSON schema

### Phase 2: Smart Field Mapper (1-2 weeks)
- [ ] Build mapping UI (source column ↔ template field)
- [ ] LLM-powered auto-suggestions
- [ ] Save/reuse mapping profiles

### Phase 3: Template Library (2 weeks)
- [ ] Design 10+ base templates
- [ ] Build template browser UI
- [ ] Component drag-and-drop system

### Phase 4: Natural Language Editor (2-3 weeks)
- [ ] Command parser with Gemini/GPT
- [ ] Action execution engine
- [ ] Chat-style interface in editor

### Phase 5: AI Layout Generator (3-4 weeks)
- [ ] Content analysis pipeline
- [ ] Multi-layout generation
- [ ] User preference learning

---

## 7. Tech Stack Additions

| Component | Current | Proposed Addition |
|-----------|---------|-------------------|
| **LLM SDK** | None | `google-generativeai`, `openai` |
| **Vector DB** | None | `chromadb` (for template similarity) |
| **Job Queue** | None | `celery` + `redis` (async AI calls) |
| **Caching** | None | `redis` (cache LLM responses) |
| **Frontend** | Konva | + `@dnd-kit` (drag-drop) |

---

## 8. API Design (New Endpoints)

```
POST /api/ai/analyze-document
  → { "type": "pdf|excel", "file": <upload> }
  ← { "schema": {...}, "suggested_template": "..." }

POST /api/ai/map-fields
  → { "source_columns": [...], "template_fields": [...] }
  ← { "mappings": [{"from": "MRP", "to": "price"}], "confidence": 0.95 }

POST /api/ai/generate-layout
  → { "content_summary": {...}, "style": "modern|classic|minimal" }
  ← { "layouts": [<template1>, <template2>, <template3>] }

POST /api/ai/execute-command
  → { "command": "make prices red", "context": <current_template> }
  ← { "updated_template": {...}, "changes": ["Updated 12 text items"] }
```

---

## 9. Estimated Costs

| Item | Monthly Cost |
|------|--------------|
| Gemini API (moderate use) | $10-30 |
| Redis (managed) | $15 |
| Additional compute (Cloud Run) | $20-50 |
| **Total incremental** | **~$45-95/month** |

---

## 10. Recommended First Step

**Start with Phase 1: AI Document Analyzer** using Gemini Flash.
- Fastest ROI
- Immediately useful feature
- Low complexity integration
- Validates LLM approach before deeper investment
