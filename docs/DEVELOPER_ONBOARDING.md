# Developer Onboarding Guide
## Catalogue Studio

Welcome to the Catalogue Studio project! This guide will help you get set up based on your role.

---

# 🚀 Quick Start (All Roles)

```bash
# 1. Clone the repository
git clone <repo-url>
cd catalogue-poc

# 2. Verify prerequisites
python3 --version  # Need 3.10+
node --version     # Need 18+
npm --version      # Need 9+
```

---

# 🔧 Backend Developer Onboarding

## Your Focus Areas
- FastAPI application (`app/`)
- PDF parsing and composition
- Database operations (SQLite)
- API design and performance

## System Requirements
| Tool | Version | Installation |
|------|---------|--------------|
| Python | 3.10+ | `brew install python@3.10` |
| pip | Latest | Included with Python |
| PDF libs | - | Installed via `requirements.txt` (`pdfplumber`, `pypdfium2`, `reportlab`) |

## Local Setup

```bash
# 1. Navigate to backend
cd app

# 2. Create virtual environment
python -m venv .venv

# 3. Activate it
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the server
./run.sh
# OR manually:
# uvicorn app.main:app --reload --port 8000
```

**Verify:** Open http://localhost:8000/docs → Swagger UI should load.

## Key Files to Understand

| File | Purpose |
|------|---------|
| `app/main.py` | FastAPI app entry, router registration, CORS |
| `app/routers/*.py` | API endpoints by domain |
| `app/services/parser.py` | PDF parsing (`pdfplumber` + `pypdfium2`) |
| `app/services/composer.py` | PDF generation |
| `app/services/db.py` | SQLite operations |
| `app/services/storage.py` | File system utilities |
| `app/models/template.py` | Pydantic data models |

## First Tasks (Suggested)

1. **Explore the API**: Use Postman collection (`docs/catalogue_api.postman_collection.json`)
2. **Upload & Parse a PDF**: Trace the flow from upload → parse → template
3. **Read `docs/API_SPECIFICATION.md`**: Understand all endpoints

## Environment Variables

```bash
export APP_PORT=8000                        # API port
export CATALOGUE_FALLBACK_FONT=/path/to.ttf # Custom font (optional)
export CATALOGUE_BG_DPI=150                 # Background render quality
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: pypdfium2` | Re-run `pip install -r requirements.txt` |
| Font rendering issues | Install system fonts or set `CATALOGUE_FALLBACK_FONT` |
| Permission denied on run.sh | `chmod +x run.sh` |

---

# 🤖 LLM Specialist Onboarding

## Your Focus Areas
- AI/ML integration architecture
- LLM API integration (Gemini, OpenAI)
- Document intelligence features
- Prompt engineering

## System Requirements
| Tool | Version | Installation |
|------|---------|--------------|
| Python | 3.10+ | Same as backend |
| Google Cloud SDK | Latest | `brew install google-cloud-sdk` |
| Ollama (optional) | Latest | `brew install ollama` |

## Local Setup

```bash
# 1. Complete Backend setup first (see above)

# 2. Install additional AI dependencies
pip install google-generativeai openai chromadb

# 3. Set up API keys
export GOOGLE_API_KEY="your-gemini-api-key"
export OPENAI_API_KEY="your-openai-key"  # Optional

# 4. (Optional) Run local LLM
ollama pull llama3
ollama run llama3
```

## Key Documents to Review

| Document | Purpose |
|----------|---------|
| `docs/LLM_ROADMAP.md` | AI feature architecture and phases |
| `PRODUCT_PLAN.md` | Product vision with AI features |
| `app/services/category_parser.py` | Current Excel parsing (to be AI-enhanced) |
| `app/services/page_templates.py` | Template generation (AI layout target) |

## Planned AI Integration Points

```
┌─────────────────────────────────────────────────────────────┐
│                    LLM Integration Points                    │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  1. Document Analyzer (NEW)                                 │
│     └─ Input: PDF image / Excel rows                        │
│     └─ Output: Structured schema, detected fields           │
│                                                             │
│  2. Field Mapper (NEW)                                      │
│     └─ Input: Source columns + Template fields              │
│     └─ Output: Mapping suggestions with confidence          │
│                                                             │
│  3. Layout Generator (NEW)                                  │
│     └─ Input: Content summary, style preference             │
│     └─ Output: Multiple template options                    │
│                                                             │
│  4. NL Command Parser (NEW)                                 │
│     └─ Input: "Make prices red and bold"                    │
│     └─ Output: Template modification instructions           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## First Tasks (Suggested)

1. **Get Gemini API key**: https://makersuite.google.com/app/apikey
2. **Test Vision API**: Send a PDF page image, get structure analysis
3. **Review `category_parser.py`**: Understand current column detection logic
4. **Prototype prompt**: Create system prompt for field mapping

## Sample Integration Code

```python
# Test Gemini integration
import google.generativeai as genai

genai.configure(api_key="YOUR_KEY")
model = genai.GenerativeModel('gemini-1.5-flash')

# Example: Analyze Excel columns
prompt = """
Analyze these Excel column headers and classify each:
Headers: ["Category", "Sub Category", "SAP CODE", "MRP ROI", "Final Image"]

For each column, return:
- field_type: category|product_name|price|code|image|description|other
- confidence: 0.0-1.0

Return as JSON array.
"""

response = model.generate_content(prompt)
print(response.text)
```

---

# 🎨 Frontend Developer Onboarding

## Your Focus Areas
- React 19 application (`web/`)
- Canvas editor (Konva.js)
- State management (Zustand)
- UI/UX polish

## System Requirements
| Tool | Version | Installation |
|------|---------|--------------|
| Node.js | 18+ | `brew install node` or nvm |
| npm | 9+ | Included with Node |

## Local Setup

```bash
# 1. Navigate to frontend
cd web

# 2. Install dependencies
npm install

# 3. Start dev server
npm run dev

# 4. Open browser
# → http://localhost:5173
```

**Important:** Backend must be running on port 8000 for API calls to work!

## Key Files to Understand

| File | Purpose |
|------|---------|
| `src/App.tsx` | Main app, layout, state initialization |
| `src/components/PageCanvas.tsx` | Konva canvas editor (core feature) |
| `src/components/PageStrip.tsx` | Page thumbnail navigation |
| `src/components/Inspector.tsx` | Property panel for selected items |
| `src/components/CatalogueGenerator.tsx` | Excel → Template wizard |
| `src/components/WelcomeScreen.tsx` | Landing page |
| `src/store/useEditor.ts` | Zustand state (pages, selection, zoom) |
| `src/api/*.ts` | API client functions |

## Component Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         App.tsx                              │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐    │
│  │                    Toolbar.tsx                       │    │
│  │  [Zoom] [Page Nav] [Dataset Toggle] [Export]        │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                             │
│  ┌──────────────┬──────────────────────┬───────────────┐   │
│  │ PageStrip.tsx│   PageCanvas.tsx     │ Inspector.tsx │   │
│  │              │                      │               │   │
│  │ [Thumbnail]  │   ┌──────────────┐   │ [Properties]  │   │
│  │ [Thumbnail]  │   │ Konva Stage  │   │ [Font]        │   │
│  │ [Thumbnail]  │   │   - Text     │   │ [Color]       │   │
│  │              │   │   - Image    │   │ [Size]        │   │
│  │              │   └──────────────┘   │               │   │
│  └──────────────┴──────────────────────┴───────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐    │
│  │              CatalogueGenerator.tsx (Modal)          │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## First Tasks (Suggested)

1. **Run the app**: Upload a PDF, edit text, export
2. **Explore Konva**: Understand `<Stage>`, `<Layer>`, `<Rect>`, `<Text>`
3. **Trace state flow**: See how `useEditor` manages pages and selection
4. **Try the generator**: Upload Excel, generate catalogue, edit it

## Useful Commands

```bash
npm run dev      # Start dev server (hot reload)
npm run build    # Production build
npm run lint     # ESLint check
npm run preview  # Preview production build
```

## State Management (Zustand)

```typescript
// Key state from useEditor.ts
interface EditorState {
  pages: PageModel[]        // All pages in document
  currentPage: number       // Active page index
  selection: string | null  // Selected item ID
  zoom: number              // Canvas zoom level
  docId?: string            // Current document ID
  
  // Dataset state
  datasetId?: number
  datasetRows?: number
  useDataset: boolean
  
  // Actions
  setPages: (pages: PageModel[]) => void
  setCurrentPage: (idx: number) => void
  updateItem: (pageIdx: number, itemId: string, props: Partial<Item>) => void
  deleteSelected: () => void
}
```

## Styling Notes

- **No Tailwind**: Uses vanilla CSS and inline styles
- **Theme colors**: Dark slate (`#0f172a`), Blue accents (`#3b82f6`)
- **Glassmorphism**: Used in WelcomeScreen for modern look

---

# 📚 Shared Resources

| Resource | Location |
|----------|----------|
| Architecture Diagram | `ARCHITECTURE.md` |
| API Specification | `docs/API_SPECIFICATION.md` |
| Product Vision | `PRODUCT_PLAN.md` |
| Resource Plan | `PROJECT_RESOURCE_PLAN.md` |
| LLM Roadmap | `docs/LLM_ROADMAP.md` |
| Release Notes | `RELEASE_NOTES.md` |
| Postman Collection | `docs/catalogue_api.postman_collection.json` |

---

# ❓ Getting Help

1. **Check existing docs**: Most answers are in the docs folder
2. **FastAPI auto-docs**: http://localhost:8000/docs
3. **React DevTools**: Install browser extension for debugging
4. **Slack/Discord**: (Add team channel here)

---

*Last Updated: February 2026*
