# Foundry AI Product Roadmap

**Last reviewed:** 2026-12-15 | **Status:** Living proposal; no backlog item is
committed until selected.

## Product direction

Build a dependable company-knowledge assistant: people upload and manage
approved material, ask questions in chat, inspect the evidence behind answers,
and use feedback to improve retrieval and response quality. Keep people in
control of external data sharing and any action that affects company systems.

The current sample documents are ecommerce-oriented, while the repository
describes a longer-term compliance and contract workflow. Keep the product
domain-neutral until the initial customer and domain are chosen.

## Principles

- **Evidence before confidence:** show the documents and passages used. A
  retrieval similarity score is not a credibility or truth score.
- **Say when evidence is missing:** do not present an ungrounded guess as a
  company-policy answer.
- **Human control:** make external processing and consequential actions
  understandable, explicit, and revocable.
- **Improve from reviewed feedback:** collect feedback for evaluation and
  curation; do not silently or automatically retrain on it.
- **Secure before scale:** authentication, authorization, and workspace
  isolation are required before confidential multi-user use.
- **Build complete vertical slices:** prefer a working user workflow over
  adding infrastructure without a concrete feature.

## Current baseline

### Chat (`/`)

- Conversation history and streamed responses.
- Fast/Deep model selection.
- Retrieval from uploaded company documents, with source names and similarity
  scores shown after the answer.
- Helpful/not-helpful feedback saved with the response.
- Explicit approval before retrieved content is sent to a remote model;
  consent can be remembered per model in the browser and revoked.

### Knowledge Base (`/knowledge`)

- Upload supported TXT, Markdown, HTML, CSV, JSON, JSONL, XLSX, and PDF files
  (20 MiB maximum per file).
- Basic document list, filename search, pagination, and removal.
- Uploaded files are parsed, indexed, and made available to chat retrieval.

### Important limitations

- The only implemented web routes are the chat at `/` and Knowledge Base at
  `/knowledge`. The sidebar also advertises Overview, Search, Crawl, Extract,
  Research, Usage, Billing, API Keys, and Team Settings, but those routes are
  not implemented yet.
- The document corpus is shared by the deployment. The API does not currently
  authenticate users or isolate tenants. Do not put confidential company
  material in a shared or publicly reachable deployment.
- Upload processing has no complete per-file progress, status, retry, or
  diagnostics workflow yet.
- Similarity describes retrieval relevance only; it does not measure source
  authority, correctness, or answer confidence.
- Feedback is stored for later evaluation and curation; there is no automated
  retraining loop.

## Page map and intended responsibility

| Page / area | Current state | Intended responsibility |
| --- | --- | --- |
| **Chat** (`/`) | Implemented; currently labelled “Overview” in navigation | Main conversation workspace: answers, citations, source inspection, feedback, and conversation management. |
| **Knowledge Base** (`/knowledge`) | Basic management page implemented | Upload lifecycle, document organization, access controls, versioning, and re-indexing. |
| **Overview** | Not a distinct page | Optional later dashboard for corpus health, recent activity, and team quality metrics. The root navigation label should not imply this exists today. |
| **Search** | Navigation only | Directly search the corpus, filter results, and inspect matching passages without starting a chat. |
| **Research** | Navigation only | Multi-document analysis and longer research briefs, always with traceable sources. |
| **Crawl / Extract** | Navigation only | Separate ingestion or extraction tools only if they support a validated workflow; otherwise remove or mark as coming soon. |
| **Usage / Billing / API Keys / Team Settings** | Navigation only | Administrative controls after identity, roles, and workspace boundaries exist. |

## Backlog

Statuses: **Proposed**, **Selected**, **In progress**, **Done**, or **Parked**.
Choose work by ID; update the status here when a feature is selected.

### Foundation and safe use

- [ ] **NAV-01 — Make navigation truthful** · Priority: P0 · Status: Proposed
  Rename `/` to Chat and hide, disable, or clearly mark unfinished sidebar
  destinations. Keep the first release focused on Chat and Knowledge Base.
  **Done when:** every active navigation item opens a working page and labels
  describe what the page actually does.

- [ ] **SEC-01 — Add federated auth and tenant isolation** · Priority: P0 before confidential data · Status: Proposed
  Use the approved OIDC/SSO design and enforce user identity, tenant
  membership, and authorization across conversations, documents, feedback,
  files, and retrieval. Follow the staged
  [authentication and tenant isolation plan](security/authentication-plan.md).
  **Done when:** one tenant cannot access another tenant’s data through any
  API or storage layer, including direct API calls.

### Knowledge Base

- [ ] **KB-01 — Show upload and indexing lifecycle** · Priority: P1 · Status: Proposed
  Show per-file progress and clear states such as uploading, indexing, ready,
  and failed. Preserve actionable errors and allow retry without re-uploading
  a successful file. **Done when:** users can tell which files are usable and
  how to recover from each failure.

- [ ] **KB-02 — Improve batch upload** · Priority: P1 · Status: Proposed
  Add drag-and-drop, per-file validation, duplicate warnings, and partial
  success handling. Keep supported formats and size limits visible before
  submission.

- [ ] **KB-03 — Add document details and lifecycle controls** · Priority: P2 · Status: Proposed
  Preview extracted text and provenance; show owner, dates, processing state,
  and indexing version; support replace, re-index, and archive.

- [ ] **KB-04 — Organize documents** · Priority: P2 · Status: Proposed
  Add collections, tags, and filters based on real user workflows. Define
  ownership and access rules before sharing collections across teams.

### Chat

- [ ] **CH-01 — Add an evidence inspector** · Priority: P1 · Status: Proposed
  Make citations open the exact excerpt and its document location (page,
  heading, or section where available). Clearly label similarity as a
  retrieval score, not a credibility score. **Done when:** users can verify an
  answer without hunting through the full file.

- [ ] **CH-02 — Handle weak or missing evidence** · Priority: P1 · Status: Proposed
  Define a retrieval threshold and an explicit “no sufficient source found”
  response. Separate supported facts from model-generated explanation.

- [ ] **CH-03 — Improve conversation controls** · Priority: P2 · Status: Proposed
  Add conversation search, rename, archive, and clearer generation
  cancellation/retry behavior.

- [ ] **CH-04 — Make source usage transparent** · Priority: P2 · Status: Proposed
  Show which sources were considered and which were used, with document
  freshness/provenance when available. Do not collapse this into an unverified
  single “credibility” number.

### Feedback and quality

- [ ] **FB-01 — Capture useful feedback context** · Priority: P1 · Status: Proposed
  Let users optionally say why an answer was unhelpful (wrong source, missing
  information, outdated document, or incorrect synthesis). Store source and
  retrieval references needed to review the issue.

- [ ] **EV-01 — Create a reviewed evaluation set** · Priority: P2 · Status: Proposed
  Build versioned questions with expected evidence and human-reviewed answer
  criteria. Measure retrieval quality separately from answer quality and run
  the set when prompts, chunking, embeddings, or models change.

- [ ] **EV-02 — Add a feedback review queue** · Priority: P2 · Status: Proposed
  Let authorized reviewers inspect feedback, correct labels, and promote
  approved examples into the evaluation set. Feedback alone must not trigger
  model training.

### Later product areas

- [ ] **INT-01 — Connect an approved document source** · Priority: P2 · Status: Proposed
  Choose one connector only after security and access requirements are clear.
  Preserve source permissions, support incremental sync, and show sync errors.

- [ ] **RSH-01 — Build source-grounded research briefs** · Priority: P3 · Status: Proposed
  Support multi-step analysis across documents with citations, visible
  uncertainty, and a reviewable brief.

- [ ] **ACT-01 — Add approved business actions** · Priority: P3 · Status: Proposed
  Only after authentication and auditability: prepare actions for review,
  pause for explicit human approval, then execute and record the result.
  Automated actions are not part of the current chat scope.

## Suggested next slice

- For the most immediate user-facing improvement: **KB-01**, upload and
  indexing status with actionable per-file failures.
- Before using confidential company material with multiple users:
  **SEC-01** is a prerequisite, not optional polish.
- For answer trust: **CH-01**, the evidence inspector.

**Selected next feature:** _None yet — choose an ID from the backlog._

## Open product decisions

- Which initial customer and domain should guide examples and specialized
  workflows: compliance/contracts, ecommerce/support, or another area?
- Should unfinished Search, Crawl, and Extract destinations be hidden, marked
  as coming soon, or developed as separate tools?
- What source metadata is needed to assess authority and freshness? Similarity
  alone must not be used as a credibility score.
- Which document stores should be connected first, if any?

## Keeping this roadmap current

1. Select one or more backlog IDs and change their status to **Selected**.
2. Move active work to **In progress**; record decisions or scope changes in
   the item.
3. Mark shipped work **Done** and update **Current baseline**.
4. Add new ideas with a stable ID, page/area, priority, and a testable outcome.
