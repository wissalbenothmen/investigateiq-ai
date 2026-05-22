# InvestigateIQ AI

> Cross-validates a journalist's source interview against every document in a case and surfaces ranked story leads — the cross-modal corroboration step that newsrooms today do by hand.

<p align="center">
  <img src="docs/screenshots/01_HERO_voice_doc_corroboration.png" alt="InvestigateIQ Sunset Holdings Procurement Fraud case showing the AI Corroborate tab open, with 11 entities, 6 documents, 18 connections, 7 timeline events; the Voice ↔ Document Corroboration card cross-validates the latest source-interview transcript with Run Corroboration and Story-Lead PDF buttons." width="720">
</p>

---

## The problem

Investigative journalists at mid-size publications chase a single thread for weeks: a source interview hints at a procurement-fraud scheme; the cross-check against company filings, contracts, and offshore filings is exhausting line-by-line work. Most teams skip the cross-validation step — it's just too slow — and publish based on the source's word, then issue corrections later. The discipline of corroborating each named entity is the difference between a story that holds and a story that doesn't.

## What this does

InvestigateIQ ingests source-interview audio (diarised Whisper Large v3), ingests case documents (OCR), extracts entities (persons / organizations / money / dates / places), cross-checks each entity against every document in the case to flag corroborated, uncorroborated (chase-list), or contradicted facts, and ranks story leads by confidence ≥ 0.6. A story-lead PDF goes to the editor with the verbatim source quote, the corroborating document quotes, and the chase-list.

## Real-world scenario

> A reporter is chasing *Sunset Holdings Procurement Fraud* — suspected $42M municipal-services kickback at Sunset Holdings LLC with multiple whistleblower tips referencing offshore wires through Geneva PBC. The case holds 11 entities, 6 documents, 18 connections, 7 timeline events. The reporter clicks **AI Corroborate** on the latest source interview (2 speakers, deepinfra-completed). InvestigateIQ surfaces: 4 corroborated entities (procurement office, Geneva PBC, two named officers), 3 chase-list entities (offshore shell #1, holding company in BVI, named broker), and 2 ranked story leads at ≥ 0.6 confidence. The reporter downloads the story-lead PDF and lines up the next round of interviews.

## Why it saves time

| Metric | Manual approach | InvestigateIQ | Improvement |
|---|---|---|---|
| Per-interview cross-validation | days, often skipped | **seconds for the AI pass** | qualitative |
| Entity catalog | manual notebook | extracted automatically per interview | qualitative |
| Chase-list maintenance | by memory | every uncorroborated entity surfaced | systematic |

## Key features

- **Diarised Whisper Large v3** with speaker_count + protection_level + is_redacted.
- **Entity extractor** for persons / organizations / money / dates / places.
- **Cross-modal corroboration** against every document in the case.
- **Corroborated / Uncorroborated / Contradicted** classifier.
- **Story-lead ranker** with confidence threshold (default ≥ 0.6).
- **Story-lead PDF** with verbatim source quote + corroborating document quotes + chase-list.
- **Case timeline + entity graph + analytics** views.
- **Source-protection columns** matching journalism domain conventions.

## How it works

The non-obvious decision was to **emit a chase-list of uncorroborated entities** as a first-class output. Most journalism tools surface what *is* corroborated; InvestigateIQ surfaces what *isn't*. That negative space is where the next reporting trip lives. The chase-list is the to-do list the reporter walks into the next round of interviews with.

## Architecture

```mermaid
flowchart LR
    Audio[Source Interview Audio] -->|Whisper diarised| Transcript
    Docs[Case Documents] -->|OCR| DocText
    Transcript --> Entities[Entity Extractor]
    Entities --> Cross[Cross-Modal Corroborator]
    DocText --> Cross
    Cross --> Corro[Corroborated]
    Cross --> Chase[Chase-List]
    Corro --> Leads[Story-Lead Ranker]
    Leads --> PDF[Story-Lead PDF]
    Chase --> PDF
```

## Screenshots

### Voice / document corroboration

<img src="docs/screenshots/01_HERO_voice_doc_corroboration.png" alt="Sunset Holdings Procurement Fraud case with the AI Corroborate tab and corroboration card." width="720">

### Entities

<img src="docs/screenshots/02_entities.png" alt="Entities extracted from the source interview." width="640">

### Timeline

<img src="docs/screenshots/03_timeline.png" alt="Case timeline with event chips." width="640">

### Analytics

<img src="docs/screenshots/04_analytics.png" alt="Case analytics with entity-mention frequencies." width="640">

### Case overview

<img src="docs/screenshots/05_case_overview.png" alt="Case overview page with status, criticality, and counters." width="640">

### Cases list

<img src="docs/screenshots/06_cases_list.png" alt="Cases list with criticality and last-touched timestamps." width="640">

### Case documents

<img src="docs/screenshots/07_case_documents.png" alt="Case documents list with OCR status per file." width="640">

### Dashboard

<img src="docs/screenshots/08_dashboard.png" alt="Investigative dashboard overview." width="640">

## Stack

- **Backend:** `fastapi`, `sqlalchemy` + PostgreSQL, `openai` SDK via DeepInfra (Whisper Large v3, diarised), GPT for the cross-modal corroborator, `reportlab` for the story-lead PDF.
- **Frontend:** `react` + `vite` + `react-router-dom`, `@tanstack/react-query`, `recharts`, dark-card investigation aesthetic.
- **Infra:** Docker Compose (api, worker, postgres, redis, frontend).

## Quick start

```bash
git clone https://github.com/wissalbenothmen/investigateiq-ai.git
cd investigateiq-ai
cp .env.example .env   # DEEPINFRA_API_KEY, OPENAI_API_KEY, JWT_SECRET
docker compose up -d
# API: http://localhost:8023/docs — UI: http://localhost:5023
```

## Limitations

- **English source interviews only today.** Multilingual support is a roadmap item.
- **Diarisation supports two speakers reliably.** 3+ active speakers need pyannote-grade diarisation in front.
- **Entity extractor is heuristic-driven.** A purpose-trained NER model for journalism entities is a roadmap item.
- **No publication-system integration.** Story-lead PDFs export; sync with Sanity / Arc / WordPress is on the roadmap.

## Roadmap

- [ ] Multilingual source-interview support.
- [ ] pyannote-grade diarisation for 3+ speaker interviews.
- [ ] Purpose-trained journalism NER model.
- [ ] CMS bidirectional integration (Sanity, Arc, WordPress).
- [x] Cross-modal corroboration with chase-list.
- [x] Story-lead ranking with confidence threshold.
- [x] Source-protection columns and audit trail.

## What I learned

- **The chase-list of uncorroborated entities** is the artifact reporters work from — not the corroborated set.
- **Diarised transcripts with source-protection columns** is the data model that respects the way real investigative journalism is organized.

## License

Released under the [MIT License](LICENSE).

## Acknowledgements

Built with [FastAPI](https://fastapi.tiangolo.com/), [SQLAlchemy](https://www.sqlalchemy.org/), [React](https://react.dev/), [Whisper](https://github.com/openai/whisper) Large v3 via [DeepInfra](https://deepinfra.com/), and [ReportLab](https://www.reportlab.com/).
