# Catalogue Studio

> **OWNER**: pranz.m(pranjalMedhi)
## Product Vision & Strategic Plan

---

# 📋 Executive Summary

**Catalogue Studio** is an AI-powered document automation platform that transforms static PDFs and raw Excel data into professional, editable catalogues in minutes—not days.

| Metric | Current State |
|--------|---------------|
| **Stage** | Beta (v1.2) |
| **Core Tech** | React + FastAPI + pdfplumber/pypdfium2/reportlab |
| **Differentiation** | Excel-to-Catalogue automation with visual editing |
| **Target Market** | B2B Manufacturing, Wholesale, Retail |

---

# 🏆 Work Completed (v1.0 → v1.2)

## Phase 1: Foundation ✅
| Feature | Status | Description |
|---------|--------|-------------|
| PDF Upload & Parse | ✅ Done | Extract text, images, and structure from any PDF |
| Background Rendering | ✅ Done | Convert PDF pages to editable canvas backgrounds |
| Canvas Editor | ✅ Done | Konva-based drag/drop/resize for all elements |
| PDF Export | ✅ Done | Rebuild PDFs with edits, font handling, multi-page |

## Phase 2: Excel Automation ✅
| Feature | Status | Description |
|---------|--------|-------------|
| Excel Dataset Import | ✅ Done | Parse .xlsx with embedded images |
| Category Hierarchy Parser | ✅ Done | Auto-detect Category → Subcategory → Product |
| Multi-Page Generator | ✅ Done | Landing, Listing, and Detail page templates |
| Template-to-Editor Flow | ✅ Done | Generated templates load directly into editor |

## Phase 3: Polish ✅
| Feature | Status | Description |
|---------|--------|-------------|
| Welcome Screen | ✅ Done | Premium landing experience |
| Page Type Headers | ✅ Done | Descriptive headers on generated pages |
| Thumbnail Previews | ✅ Done | Visual previews for template pages |
| Developer Resources | ✅ Done | Postman collection, API docs, architecture |

---

# 🎯 Product Vision

## The Problem
**Manufacturers and wholesalers waste 40+ hours per catalogue update.**

Current workflow:
1. Export data from ERP/Excel → Manual
2. Send to designer → 3-5 day turnaround
3. Review & revision cycles → 2-3 rounds
4. Final PDF generation → More waiting

## Our Solution
**One-click catalogue generation with full customization.**

```
Excel Upload → AI Analysis → Auto-Layout → Visual Edit → Export PDF
     ↓              ↓            ↓             ↓            ↓
   5 sec        10 sec       30 sec        5 min       Instant
```

**Total time: Under 10 minutes** (vs. days/weeks traditionally)

---

# 📊 Competitive Analysis

## Direct Competitors

| Product | Pricing | Strengths | Weaknesses | Our Advantage |
|---------|---------|-----------|------------|---------------|
| **Canva** | $12.99/mo | Beautiful templates, easy UI | No Excel automation, manual data entry | 10x faster for data-driven catalogues |
| **Adobe InDesign** | $22.99/mo | Professional-grade | Steep learning curve, no Excel-to-PDF | Zero learning curve, instant results |
| **Flipsnack** | $14/mo | Digital flipbooks | Limited print export, no automation | Print-ready PDFs, full automation |
| **Catalog Machine** | $49/mo | E-commerce focus | Rigid templates, US-only | Flexible editing, global |
| **Pagination.com** | Custom | High-volume automation | Enterprise pricing, complex setup | SMB-friendly, self-serve |

## Indirect Competitors

| Category | Examples | Gap We Fill |
|----------|----------|-------------|
| ERP Systems | SAP, Oracle | No design capability |
| Spreadsheets | Excel, Sheets | No visual output |
| Design Tools | Figma, Sketch | No data integration |

## Our Unique Position

```
                    ┌─────────────────────────────────────┐
                    │         CATALOGUE STUDIO            │
                    │   Excel Automation + Visual Editor  │
                    └─────────────────────────────────────┘
                                    ▲
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
   ┌────┴────┐               ┌──────┴──────┐             ┌──────┴──────┐
   │  DATA   │               │   DESIGN    │             │ AUTOMATION  │
   │  TOOLS  │               │    TOOLS    │             │    TOOLS    │
   │ (Excel) │               │  (Canva)    │             │ (Pagination)│
   └─────────┘               └─────────────┘             └─────────────┘
```

---

# 🚀 SaaS Product Vision

## Product Tiers

### Tier 1: Free
- 3 catalogues/month
- 50 pages max
- Watermark on export
- Community templates

### Tier 2: Pro ($29/month)
- Unlimited catalogues
- 500 pages/catalogue
- No watermark
- Premium templates
- Priority support

### Tier 3: Business ($99/month)
- Everything in Pro
- AI-powered features
- Custom branding/white-label
- API access
- Team collaboration (5 seats)

### Tier 4: Enterprise (Custom)
- Unlimited seats
- On-premise option
- Custom integrations (SAP, Oracle)
- Dedicated account manager

## Revenue Projections

| Year | Users | MRR | ARR |
|------|-------|-----|-----|
| Y1 | 500 | $8,000 | $96,000 |
| Y2 | 2,000 | $40,000 | $480,000 |
| Y3 | 5,000 | $120,000 | $1.44M |

---

# 🛠 Technical Roadmap

## Q1 2026: AI Integration
- [ ] Gemini API for document analysis
- [ ] Smart field mapping (Excel ↔ Template)
- [ ] Natural language editing commands

## Q2 2026: Template Marketplace
- [ ] 50+ professional templates
- [ ] User-submitted templates
- [ ] Template customization wizard

## Q3 2026: Collaboration
- [ ] Multi-user editing
- [ ] Comments & annotations
- [ ] Version history

## Q4 2026: Enterprise Features
- [ ] SSO/SAML authentication
- [ ] Audit logs
- [ ] API rate limiting & analytics

---

# 🎨 Design System Evolution

## Current (v1.2)
- Basic Konva canvas
- Manual positioning
- Single-user

## Target (v2.0)
| Feature | Status | Priority |
|---------|--------|----------|
| Snap-to-grid | 🔜 Planned | High |
| Smart guides | 🔜 Planned | High |
| Undo/Redo (50 levels) | 🔜 Planned | High |
| Layer management | 🔜 Planned | Medium |
| Component library | 🔜 Planned | Medium |
| Keyboard shortcuts | 🔜 Planned | Medium |
| Style presets | 🔜 Planned | Low |

---

# 💰 Go-to-Market Strategy

## Target Segments

### Primary: Manufacturing SMBs
- **Pain**: Manual catalogue updates
- **Size**: 10-500 employees
- **Budget**: $50-200/month for tools
- **Channels**: LinkedIn, Trade shows, Google Ads

### Secondary: E-commerce Wholesalers
- **Pain**: Keeping product sheets current
- **Size**: 5-100 employees
- **Budget**: $30-100/month
- **Channels**: Shopify App Store, BigCommerce

### Tertiary: Marketing Agencies
- **Pain**: Client catalogue requests
- **Size**: 2-20 employees
- **Budget**: $100-500/month (per client)
- **Channels**: Referrals, Content marketing

## Launch Sequence

1. **Private Beta** (Current) → 50 users, feedback loop
2. **Public Beta** (Q1 2026) → Product Hunt launch
3. **GA + Pricing** (Q2 2026) → Paid tiers active
4. **Enterprise** (Q4 2026) → Sales-led motion

---

# 📈 Success Metrics

| Metric | Current | 6-Month Target | 12-Month Target |
|--------|---------|----------------|-----------------|
| Active Users | 5 | 200 | 1,000 |
| Catalogues Generated | 50 | 2,000 | 15,000 |
| Avg. Time to Export | 8 min | 5 min | 3 min |
| NPS Score | N/A | 40+ | 50+ |
| Churn Rate | N/A | <8% | <5% |

---

# 🔑 Key Differentiators for SaaS

1. **Speed**: 10 minutes vs. days
2. **No Design Skills Required**: AI + templates do the work
3. **Data-First**: Excel is the source of truth
4. **Flexibility**: Edit every element post-generation
5. **Print-Ready**: High-fidelity PDF export

---

# 📝 Next Actions

| Priority | Action | Owner | Timeline |
|----------|--------|-------|----------|
| 🔴 High | Deploy to Google Cloud | Dev | Week 1-2 |
| 🔴 High | Add user authentication | Dev | Week 2-3 |
| 🟡 Medium | Create 10 premium templates | Design | Week 3-4 |
| 🟡 Medium | Integrate Gemini for AI features | Dev | Week 4-6 |
| 🟢 Low | Build marketing landing page | Marketing | Week 6-8 |

---

*Document Version: 1.0 | Last Updated: February 2026*
