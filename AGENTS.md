# Agents & Orchestration

This document defines the agentic capabilities, roles, and rules of engagement for the Foundry AI platform. We use a multi-agent architecture to separate concerns between retrieval, action execution, and safety auditing.

## Core Principles

1.  **Human-in-the-Loop (HITL):** Any action involving external systems, PII, or sensitive company data *must* require explicit human approval.
2.  **Grounding & Verifiability:** Every response must be tied to a specific source. If the system cannot find a verifiable source, it must state so clearly rather than hallucinating.
3.  **Stateful Orchestration:** We use **LangGraph** to manage complex, multi-turn state machines, especially for human-in-the-loop approval flows.
4.  **Traceability:** Every agent interaction, reasoning step, and tool call must be logged and accessible for audit and evaluation.

## Agent Roles

### 1. The Researcher (Retrieval & Synthesis)
- **Domain:** Knowledge Retrieval, Summarization, and Analysis.
- **Responsibilities:**
    - Parsing complex documents (Legal, HR, Finance).
    - Synthesizing answers from multiple sources.
    - Generating citations for every claim.
- **Tools:** Vector Search, Metadata Filters, Document Parsers.

### 2. The Action Executor (Workflows & Integrations)
- **Domain:** Executing business processes and interacting with external systems.
- **Responsibilities:**
    - Formulating structured calls to external APIs (e.g., notifying a user, updating a record).
    - Preparing "Approval Requests" for the human-in-the-loop gateway.
- **Tools:** API Connectors, Database Writers, Notification Services.

### 3. The Compliance Auditor (Safety & Grounding)
- **Domain:** Quality Control and Security.
- **Responsibilities:**
    - Reviewing agent-generated responses before they reach the user.
    - Verifying that citations are accurate.
    - Ensuring no PII or restricted data is leaked in the chat.
- **Integration:** Operates as a "Guardrail" step in the LangGraph flow.

## Orchestration & Workflow

We utilize **LangGraph** to define the flow of interactions. Unlike linear chains, LangGraph allows us to create "cycles" and "wait states."

**Example Flow: Requesting a Legal Notice**
1.  **Researcher** identifies the correct contract terms.
2.  **Researcher** drafts the notice text.
3.  **Action Executor** prepares the notice for sending.
4.  **System** pauses (State: `Awaiting_Approval`).
5.  **User** approves/edits the notice.
6.  **Action Executor** sends the notification to the external system.
7.  **Compliance Auditor** logs the transaction.

## Evaluation & Feedback
- All agents are evaluated against a **Golden Dataset** of human-verified Q&A pairs.
- **LangSmith** is used for tracing every node in the LangGraph to identify where retrieval or generation failed.

---
*This document is a living blueprint. As we implement specific features (e.g., HR, Legal), new agent roles and specialized tools will be added.*
