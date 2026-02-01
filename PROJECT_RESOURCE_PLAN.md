# Project Resource & Execution Plan
## Transforming Catalogue Studio POC to Shippable Product

### 1. Executive Summary
To transform the current POC into a production-ready SaaS product, you do **not** need a large team. By leveraging AI (like Gemini/Agentic Tools) for boilerplate, testing, and refactoring, a **lean team of 2 Senior Developers** is sufficient to ship an MVP in **6-8 weeks**.

The key strategy is **AI-Augmented Development**: Humans accept high-level architectural decisions and "hard" logic (e.g., PDF rendering quirks, Canvas interactions), while AI handles CRUD, UI components, tests, and documentation.

---

### 2. Required Team Composition
**Total Humans**: 2 Full-Time Developers.

#### A. Lead Full-Stack Engineer (The Architect)
*   **Focus**: Backend architecture, Infrastructure, Complex PDF Logic.
*   **Key Skills**:
    *   **Python/FastAPI**: Deep knowledge for the core engine.
    *   **System Design**: Async queues (Celery/BullMQ) for PDF generation (crucial for scaling).
    *   **Cloud/DevOps**: Google Cloud Run, Terraform, Docker.
    *   **Database**: PostgreSQL optimization.
*   **AI Pair-Programming Role**:
    *   *Human*: Defines API contracts and database schema.
    *   *AI*: Writes the Pydantic models, SQL migrations, and CRUD router implementations.

#### B. Product Engineer (Frontend Specialist)
*   **Focus**: Canvas Editor, UI/UX, State Management.
*   **Key Skills**:
    *   **React/TypeScript**: Advanced proficiency.
    *   **Canvas/WebGL**: Experience with HTML5 Canvas or libraries like **Konva.js** (critical for the editor).
    *   **State Management**: Zustand/Redux for complex history (undo/redo) sequences.
*   **AI Pair-Programming Role**:
    *   *Human*: Solves complex canvas interaction bugs (e.g., "snap-to-grid" math).
    *   *AI*: Generates React components, Tailwind styles, and unit tests for utilities.

---

### 3. The AI-Assisted Workflow
**"The 10x Developer Pipeline"**

| Phase | Human Responsibility 🧠 | AI Responsibility 🤖 | Efficiency Gain |
| :--- | :--- | :--- | :--- |
| **1. Planning** | Define features, write PRDs, choose tech stack. | Generate "Implementation Plans", scaffold folder structures, suggest libraries. | 30% |
| **2. Core Logic** | Complex math (canvas), performance tuning, security audits. | Writing generic CRUD endpoints, DTOs, validation logic, regex patterns. | 60% |
| **3. UI/Frontend** | UX interactions, animations, complex state flows. | generating CSS/Tailwind (glassmorphism), responsive layouts, simple components. | 70% |
| **4. Testing** | Defining edge cases, integration test strategy. | Writing the actual pytest/Jest test suites, creating mock data fixtures. | 80% |
| **5. Ops/Docs** | Architecture review, production debugging. | Writing Swagger docs, READMEs, Dockerfiles, Terraform scripts. | 90% |

---

### 4. Roadmap to MVP (6-8 Weeks)

#### Phase 1: Foundation (Weeks 1-2)
*   **Goal**: Move from local files to Cloud.
*   **Human**: Setup Clerk/Auth0 for authentication, configure Google Cloud Run & Cloud SQL.
*   **AI**: Refactor local file storage code to implement an `S3/GCS` interface. Generate Auth middleware.

#### Phase 2: The Async Engine (Weeks 3-4)
*   **Goal**: Handle concurrent users generating large PDFs.
*   **Human**: Design Redis + Celery worker architecture.
*   **AI**: Write the worker entry points, job status polling endpoints, and error handling wrappers.

#### Phase 3: Editor Polish (Weeks 5-6)
*   **Goal**: "Figma-lite" experience.
*   **Human**: Implement Undo/Redo, Snap-lines, Keyboard shortcuts.
*   **AI**: Create the "Properties Panel" for every new item type, generate tooltips, basic icon components.

#### Phase 4: Launch Prep (Weeks 7-8)
*   **Goal**: Stability & Billing.
*   **Human**: Stripe integration, security audit.
*   **AI**: Generate complete E2E test suite (Playwright), write user documentation/guides.

---

### 5. Cost Estimation (Monthly)
*   **Infrastructure (GCP)**: ~$100-200 (Cloud Run scales to zero).
*   **Tooling**:
    *   AI Coding Assistant (Cursor/Copilot/Gemini): $20-40/user.
    *   Auth Provider (Clerk/Auth0): Generic free tier for <5000 MAU.
