# Learning path

Build in small stages. At each stage, explain the trade-off in your own words
before adding the next layer. The questions are prompts for investigation, not
requirements with predetermined answers.

## 1. HTTP boundary and a local model

The FastAPI health/info endpoints, configuration, error contract, and
non-streaming Ollama generation endpoint are in place. Run the API and call
`POST /api/v1/generations`, then connect it from Next.js. Add SSE response
streaming after the non-streaming request works end to end.

Ask yourself:

- Why should the browser call the application API instead of Ollama directly?
- What should the API own, and what belongs in the UI?
- Which model failures should the API expose as stable Problem Details?
- What behavior will need to change when responses stream and clients
  disconnect?

## 2. Model comparison and evaluation

Make model selection configurable. Create a small, repeatable set of prompts and
record model name, settings, latency, and observed quality. Add expected outputs
or evaluation criteria that fit each task rather than assuming exact wording.

Ask yourself:

- What is a fair comparison when models differ in size, speed, and context
  limits?
- Which tasks need a factual answer, and which allow multiple good answers?
- How will you detect a regression instead of relying on one impressive demo?

## 3. Documents and retrieval

Start with a narrow set of document formats. Add extraction and chunking with
source metadata before adding embeddings. Then persist chunks and vectors with
PostgreSQL/pgvector and evaluate retrieval independently from generation.

Ask yourself:

- How will you preserve page numbers, table structure, units, and dates?
- What makes two chunks useful together, or a chunk too large to retrieve well?
- How will the user inspect evidence behind an answer?
- What should happen when retrieval finds no relevant evidence?
- Which financial questions require calculation or structured data rather than
  language-model generation?

## 4. Events and reliable processing

First define observable document lifecycle transitions and their meaning.
Introduce asynchronous processing or a message broker only when latency,
retries, independent consumers, or reliability requirements justify it.

Ask yourself:

- Is this an event describing something that happened, or a command requesting
  work?
- Who needs the event, how long must it be retained, and what happens on retry?
- Can a consumer safely process the same event more than once?
- Do you need a broker yet, or is a synchronous call and structured log enough?

## 5. Deployment and AWS

Before moving beyond the local machine, map which data and processing leave the
device. Then compare a small deployment against its cost, operational burden,
privacy requirements, and inference options.

Ask yourself:

- Where do documents, prompts, embeddings, and logs live?
- If the API runs in AWS but Ollama runs on your Mac, how can the API reach it
  safely—and should it?
- How will secrets, access control, backups, and deletion work?
- Does a cloud model change the quality, latency, and privacy trade-off?
- Which boundaries in the application genuinely need to remain portable?

## Working principle

Prefer the smallest implementation that lets you test a meaningful hypothesis.
Write down what you expected, measure what happened, and update the architecture
decision when the evidence or project constraints change.
