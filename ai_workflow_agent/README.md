# AI Workflow Automation Agent

A beginner-friendly AI agent that automates workflows, built step-by-step with clear explanations.

**Version:** 0.1.0  
**Purpose:** Learn how to build an AI agent from scratch using simple Python concepts.

---

## Table of Contents

1. [What Is This Project?](#what-is-this-project)
2. [Architecture Overview](#architecture-overview)
3. [Step 1: Problem Definition](#step-1-problem-definition)
4. [Step 2: JSON Contract & Validation](#step-2-json-contract--validation)
5. [Step 3: Planner Agent](#step-3-planner-agent)
6. [Step 4: Document Ingestion](#step-4-document-ingestion)
7. [Step 5: Embeddings](#step-5-embeddings)
8. [Project Structure](#project-structure)
9. [How to Run](#how-to-run)
10. [Next Steps](#next-steps)

---

## What Is This Project?

### The Goal

Build an **AI Workflow Automation Agent** that can:
- Read documents (PDF, text, markdown)
- Understand what you want to accomplish
- Break your goal into executable tasks
- Use tools (search, read, write files)
- Remember context (short-term and long-term memory)
- Recover from failures

### Simple Analogy

Think of this agent like a **smart assistant**:
1. You say: "Summarize the quarterly report"
2. It thinks: "I need to find the report, read it, then summarize"
3. It plans: Step 1 → Step 2 → Step 3
4. It executes: Each step runs in order
5. You get: The summary you asked for

### What This Agent CAN Do

| Capability | Example |
|------------|---------|
| Read documents | "Read this PDF and tell me what's in it" |
| Break down goals | "Research X" → Search → Read → Summarize |
| Use tools | Search files, read/write files, call APIs |
| Remember context | Recall previous conversations |
| Recover from errors | Retry failed steps or try alternatives |

### What This Agent CANNOT Do

| Limitation | Why |
|------------|-----|
| Truly "understand" like humans | Uses patterns, not real comprehension |
| Run arbitrary code | Security risk — only predefined tools allowed |
| Guarantee correctness | LLMs can make mistakes |
| Access unauthorized resources | Only tools we explicitly give it |

---

## Architecture Overview

We use a **Planner → Validator → Executor** pattern for safety and reliability:

```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│   USER GOAL: "Summarize the sales report"                   │
│       │                                                     │
│       ▼                                                     │
│   ┌─────────┐    ┌───────────┐    ┌──────────┐             │
│   │ PLANNER │ →  │ VALIDATOR │ →  │ EXECUTOR │             │
│   │  (LLM)  │    │  (Code)   │    │  (Code)  │             │
│   └─────────┘    └───────────┘    └──────────┘             │
│       │               │                │                    │
│   Creates JSON    Checks JSON     Runs tools               │
│   plan            is valid        step by step             │
│       │                                │                    │
│       ▼                                ▼                    │
│   ┌────────────────────────────────────────┐               │
│   │              MEMORY                     │               │
│   │  (Remembers context and past actions)   │               │
│   └────────────────────────────────────────┘               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Why This Pattern?

| Component | What It Does | What It DOESN'T Do |
|-----------|--------------|-------------------|
| **Planner** | Thinks, creates JSON plan | Execute anything |
| **Validator** | Checks plan is safe/valid | Think or execute |
| **Executor** | Runs predefined tools only | Think or improvise |

**Key Insight:** The LLM (which can hallucinate) **never directly runs code**. Only validated, predefined actions can execute.

---

## Step 1: Problem Definition

> **Goal:** Understand what we're building and why.

### What is an AI Workflow Automation Agent?

An AI Workflow Automation Agent is a program that:

1. **Listens** to what you want to accomplish (your goal)
2. **Thinks** about how to break that goal into smaller tasks
3. **Acts** by running those tasks using tools
4. **Remembers** what it did and learned

### Real-World Example

**You say:** "Find the latest sales report, extract key numbers, and draft an email summary for my manager."

**The agent does:**

```
GOAL: Draft email with sales report summary

STEP 1: [SEARCH] Find "sales report" in documents
        → Found: sales_q4_2024.pdf

STEP 2: [READ] Read the PDF content
        → Extracted text with numbers

STEP 3: [EXTRACT] Pull out key figures
        → Revenue: $1.2M, Growth: 15%

STEP 4: [WRITE] Draft email
        → "Hi Manager, Q4 sales were strong..."

RESULT: Email draft ready for review
```

### Files Created in This Step

| File | Purpose |
|------|---------|
| `config.py` | Project settings and allowed actions |
| `main.py` | Entry point of the application |

### Key Takeaways

- **Separation of concerns**: Planner thinks, Validator checks, Executor acts
- **Allowed actions list**: Agent can only do what we explicitly permit
- **Safety first**: LLM never directly executes code

---

## Step 2: JSON Contract & Validation

> **Goal:** Define exactly what format the Planner must output.

### What is a JSON Contract?

A **contract** is an agreement about the format of data exchanged between components.

Think of it like a **form** you fill out:
- The form has specific fields (name, address, phone)
- You can't add random fields
- Each field has a type (text, number, date)
- Some fields are required, some optional

### Why Constraints Are Important

| Without Contract | With Contract |
|------------------|---------------|
| Free-form text | Structured JSON only |
| Any action possible | Only allowed actions |
| Hard to validate | Easy to check |
| Unpredictable | Predictable |

### The JSON Schema

#### Plan Structure

```json
{
    "goal": "What the user wants to achieve",
    "tasks": [
        {
            "id": 1,
            "action": "action_name",
            "description": "What this task does",
            "parameters": { ... },
            "depends_on": []
        }
    ]
}
```

#### Task Structure

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | integer | Yes | Unique task identifier |
| `action` | string | Yes | Must be from allowed list |
| `description` | string | Yes | Human-readable description |
| `parameters` | object | Yes | Action-specific parameters |
| `depends_on` | array | No | IDs of tasks that must complete first |

#### Allowed Actions

| Action | Required Parameters | Description |
|--------|---------------------|-------------|
| `search` | `query` | Search for information |
| `read_file` | `file_path` | Read a file's contents |
| `write_file` | `file_path`, `content` | Write to a file |
| `summarize` | `text` | Summarize text |
| `extract` | `text`, `what_to_extract` | Extract specific info |
| `answer` | `answer` | Return final answer |

### Example Valid Plan

```json
{
    "goal": "Find and summarize the Q4 sales report",
    "tasks": [
        {
            "id": 1,
            "action": "search",
            "description": "Search for Q4 sales report",
            "parameters": {"query": "Q4 sales report 2024"},
            "depends_on": []
        },
        {
            "id": 2,
            "action": "read_file",
            "description": "Read the report file",
            "parameters": {"file_path": "{{result_of_task_1}}"},
            "depends_on": [1]
        },
        {
            "id": 3,
            "action": "summarize",
            "description": "Summarize the content",
            "parameters": {"text": "{{result_of_task_2}}"},
            "depends_on": [2]
        },
        {
            "id": 4,
            "action": "answer",
            "description": "Return the summary",
            "parameters": {"answer": "{{result_of_task_3}}"},
            "depends_on": [3]
        }
    ]
}
```

### The Validator

The validator checks:
- ✅ Is it valid JSON structure?
- ✅ Are all required fields present?
- ✅ Is the action in the allowed list?
- ✅ Are all required parameters provided?
- ✅ Do dependencies reference valid task IDs?

**Example validation:**

```python
from validator import validate_plan

is_valid, errors = validate_plan(my_plan)

if is_valid:
    print("✅ Plan is valid!")
else:
    print("❌ Errors:", errors)
```

### Files Created in This Step

| File | Purpose |
|------|---------|
| `schema.py` | JSON schema definition |
| `validator/validator.py` | Validation logic |
| `validator/__init__.py` | Package exports |

### Key Takeaways

- **JSON-only output** makes plans easy to parse and validate
- **Allowed actions list** is a security feature
- **Required parameters** prevent incomplete tasks
- **The validator is the gatekeeper** — nothing executes without passing validation

---

## Step 3: Planner Agent

> **Goal:** Convert a user's goal into a structured JSON plan.

### What is the Planner?

The **Planner** is the "brain" of our agent. It:
1. Takes a user's goal (like "Summarize the sales report")
2. Thinks about what steps are needed
3. Outputs a **structured JSON plan** (following our schema)

**Critical Rule:** The Planner uses an LLM but **NEVER executes anything**. It only produces a plan.

### How It Works

```
USER GOAL: "Find and summarize the Q4 report"
                    │
                    ▼
            ┌─────────────┐
            │   PLANNER   │
            │    (LLM)    │
            └─────────────┘
                    │
                    ▼
            JSON PLAN OUTPUT
```

### The System Prompt

The system prompt tells the LLM exactly how to behave:

```
You are a task planning assistant. Your ONLY job is to create execution plans.

IMPORTANT RULES:
1. You ONLY output valid JSON - nothing else
2. You NEVER execute tasks - you only plan them
3. You ONLY use the allowed actions listed below
4. Each task must have all required fields

ALLOWED ACTIONS:
- search: Required: "query"
- read_file: Required: "file_path"
- write_file: Required: "file_path", "content"
- summarize: Required: "text"
- extract: Required: "text", "what_to_extract"
- answer: Required: "answer"

OUTPUT FORMAT (strict JSON):
{
    "goal": "...",
    "tasks": [...]
}

DO NOT:
- Add explanations outside the JSON
- Use actions not in the allowed list
- Output anything other than JSON
```

### Why This Prompt Design Works

| Prompt Element | Purpose |
|----------------|---------|
| "ONLY output valid JSON" | Ensures parseable output |
| "NEVER execute tasks" | Reinforces safety boundary |
| "ONLY use the allowed actions" | Prevents unauthorized actions |
| List of allowed actions | Clear reference for the LLM |
| "DO NOT" section | Explicitly prevents common mistakes |

### Using the Planner

```python
from planner import Planner

# Create planner (mock for testing, openai for production)
planner = Planner(provider="mock")

# Generate a plan
plan = planner.create_plan("Read the quarterly report and summarize it")

# Result:
# {
#     "goal": "Read the quarterly report and summarize it",
#     "tasks": [
#         {"id": 1, "action": "read_file", ...},
#         {"id": 2, "action": "summarize", ...},
#         {"id": 3, "action": "answer", ...}
#     ]
# }
```

### Mock vs Real LLM

| Provider | API Key? | Use Case |
|----------|----------|----------|
| `mock` | No | Testing without costs |
| `openai` | Yes | Production use |

```python
# For testing (no API key needed)
planner = Planner(provider="mock")

# For production
planner = Planner(provider="openai", api_key="sk-...")
```

### Files Created in This Step

| File | Purpose |
|------|---------|
| `planner/planner.py` | Main planner logic |
| `planner/prompts.py` | System and user prompts |
| `planner/__init__.py` | Package exports |

### Key Takeaways

- **System prompt** precisely controls LLM behavior
- **Few-shot examples** help LLM understand expected output
- **JSON-only output** is easy to parse and validate
- **Mock provider** lets you test without API costs
- **Low temperature** (0.2) = more predictable outputs

---

## Step 4: Document Ingestion

> **Goal:** Read documents and split them into searchable chunks.

### What is Document Ingestion?

**Document ingestion** is the process of:
1. **Reading** files (PDFs, text files, markdown)
2. **Extracting** the text content
3. **Chunking** the text into smaller pieces

### Why Do We Need Chunking?

**Analogy:** You can't eat a whole pizza at once — you cut it into slices.

LLMs have **token limits** (how much text they can process):
- GPT-3.5: ~4,000 tokens (~3,000 words)
- GPT-4: ~8,000-128,000 tokens

A 50-page document won't fit! So we:
1. Split it into chunks (e.g., 500 words each)
2. Store each chunk separately
3. Retrieve only the relevant chunks when needed

### The Document Loader

Reads different file types:

| Function | File Type | How It Works |
|----------|-----------|--------------|
| `load_text_file()` | `.txt` | Opens file, reads content |
| `load_markdown_file()` | `.md` | Same as text |
| `load_pdf_file()` | `.pdf` | Uses PyPDF2 to extract text |
| `load_document()` | Any | Auto-detects type by extension |

```python
from rag import load_document

doc = load_document("report.pdf")
print(doc["content"])       # The text
print(doc["metadata"])      # Source, type, pages, etc.
```

### Chunking Strategies

| Method | How It Works | Best For |
|--------|--------------|----------|
| `characters` | Split every N characters | Simple, fast |
| `sentences` | Split on sentence boundaries | Preserves sentences |
| `paragraphs` | Split on paragraph boundaries | **Best for meaning** |

**Paragraph-based chunking is recommended** because it preserves context.

```python
from rag import chunk_by_paragraphs

chunks = chunk_by_paragraphs(text, max_chunk_size=500)
# Returns: ["First paragraph...", "Second paragraph...", ...]
```

### The Ingestion Pipeline

Combines loading and chunking:

```python
from rag import ingest_folder

# Ingest all documents in a folder
chunks = ingest_folder("./documents", chunk_size=500)

# Each chunk:
# {
#     "content": "The actual text...",
#     "metadata": {
#         "source": "report.pdf",
#         "chunk_index": 0,
#         "total_chunks": 5
#     }
# }
```

### Visual Flow

```
   report.pdf              notes.txt            readme.md
       │                       │                     │
       └───────────┬───────────┴─────────┬───────────┘
                   ▼                     ▼
          ┌─────────────────────────────────────┐
          │           LOADER                    │
          │   (extract text from files)         │
          └─────────────────────────────────────┘
                            │
                   "Long text content..."
                            │
                            ▼
          ┌─────────────────────────────────────┐
          │           CHUNKER                   │
          │   (split into smaller pieces)       │
          └─────────────────────────────────────┘
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
          [Chunk 1]    [Chunk 2]    [Chunk 3]
```

### Files Created in This Step

| File | Purpose |
|------|---------|
| `rag/loader.py` | Load documents from files |
| `rag/chunker.py` | Split text into chunks |
| `rag/ingest.py` | Ingestion pipeline |
| `data/documents/` | Sample documents folder |

### Key Takeaways

- **Chunking is essential** for handling large documents
- **Paragraph-based chunking** preserves meaning best
- **Metadata is preserved** so we know where each chunk came from
- **The pipeline is modular** — loader and chunker are separate

---

## Step 5: Embeddings

> **Goal:** Convert text into numbers that computers can compare.

### What Are Embeddings?

**Embeddings** convert text into numerical vectors that computers can understand:

- Text: "The cat sat on the mat"
- Embedding: `[0.23, -0.45, 0.12, 0.89, ...]` (384+ numbers)

**Why numbers?** Because computers can:
- Compare numbers easily (is 0.5 close to 0.6? Yes!)
- Search through millions of numbers quickly
- Find "similar" texts by finding similar numbers

### Simple Analogy: GPS Coordinates

Imagine every piece of text has a "location" in meaning-space:

```
                    ▲ Topic: Animals
                    │
         "dogs"  ●  │  ● "cats"
                    │
    ────────────────┼────────────────► Topic: Technology
                    │
        "Python" ●  │  ● "JavaScript"
                    │
```

Texts about similar topics are **close together** in this space.

### Available Embedders

| Embedder | API Key? | Quality | Use Case |
|----------|----------|---------|----------|
| `MockEmbedder` | No | Fake (hash-based) | Testing pipeline |
| `OpenAIEmbedder` | Yes | Excellent | Production |
| `SentenceTransformerEmbedder` | No | Good | Free production |

```python
from rag import create_embedder

# For testing (no API needed)
embedder = create_embedder("mock")

# For production with OpenAI
embedder = create_embedder("openai", api_key="sk-...")

# For free production (runs locally)
embedder = create_embedder("sentence_transformers")
```

### Using Embeddings

```python
embedder = create_embedder("mock")

# Embed single text
embedding = embedder.embed_text("Hello world")
# Returns: [0.23, -0.45, 0.12, ...] (384 numbers)

# Embed multiple texts
embeddings = embedder.embed_texts(["Hello", "World"])
# Returns: [[...], [...]]
```

### The Vector Store

A **vector store** is a database for embeddings that enables fast similarity search:

```python
from rag import SimpleVectorStore, create_embedder

# Create store and embedder
store = SimpleVectorStore()
embedder = create_embedder("mock")

# Add texts
store.add_texts(["Machine learning is AI", "Dogs are pets"], embedder)

# Search for similar texts
results = store.search("What is artificial intelligence?", embedder, top_k=3)
# Returns the 3 most similar texts with similarity scores
```

### Similarity Calculation: Cosine Similarity

We compare embeddings using **cosine similarity**:

```
         Text A embedding
              ↓
         [0.5, 0.3, 0.2]
              ↗ angle = similarity
         [0.4, 0.4, 0.1]
              ↑
         Text B embedding

Small angle (close vectors) = High similarity = Texts are related
```

| Score | Meaning |
|-------|---------|
| 1.0 | Identical |
| 0.5+ | Very similar |
| 0.0 | Unrelated |
| -1.0 | Opposite |

### Complete RAG Pipeline

```
┌─────────────────────────────────────────────────────────────┐
│                     RAG PIPELINE                            │
└─────────────────────────────────────────────────────────────┘

   INDEXING PHASE (done once):
   
   Documents → Loader → Chunker → Embedder → Vector Store
       │          │         │          │           │
   [PDF,TXT]  [Extract]  [Split]   [Numbers]   [Save]

   ─────────────────────────────────────────────────────────

   SEARCH PHASE (at query time):
   
   User Query → Embedder → Compare to Store → Top Matches
       │            │              │               │
   "revenue?"  → [0.3,...]  → find similar → [chunk2, chunk5]
```

### Why Mock Embeddings Show Random Results

The mock embedder creates embeddings based on **text hash**, not meaning:
- "cat" and "kitten" get **different** random embeddings

Real embedders (OpenAI, SentenceTransformers) would give similar texts **similar** embeddings.

**Mock is for testing the pipeline, not for real semantic search.**

### Files Created in This Step

| File | Purpose |
|------|---------|
| `rag/embeddings.py` | Embedding providers |
| `rag/vector_store.py` | Store and search embeddings |
| `rag/test_rag_pipeline.py` | Complete pipeline test |
| `data/vector_store.json` | Saved embeddings |

### Key Takeaways

- **Embeddings** = text converted to numbers for comparison
- **Similar texts** = similar numbers = found by search
- **Vector store** = database optimized for similarity search
- **Cosine similarity** = measures angle between vectors
- **Mock embedder** = for testing only, not real semantic search

---

## Step 6: Retrieval (RAG)

> **Goal:** Connect the retrieval system to the Planner, so the agent can search documents before planning.

### What is RAG?

**RAG = Retrieval Augmented Generation**

Instead of asking the LLM to answer from memory (which can be wrong), we:
1. **Retrieve** relevant information from our documents first
2. **Augment** the prompt with this information
3. **Generate** an answer based on actual data

### Why RAG Matters

```
WITHOUT RAG:                         WITH RAG:
User: "What was Q4 revenue?"         User: "What was Q4 revenue?"
         ↓                                    ↓
      [LLM]                           [Search documents]
         ↓                                    ↓
"I don't know" or wrong answer        Found: "Revenue: $12.5M"
                                              ↓
                                      [LLM + context]
                                              ↓
                                      "Q4 revenue was $12.5M"
```

| Without RAG | With RAG |
|-------------|----------|
| LLM guesses from training data | LLM uses your actual documents |
| Can hallucinate (make things up) | Grounded in real data |
| No access to private data | Searches your files |
| Knowledge cutoff limits | Always up-to-date |

### The Retriever

The `Retriever` class wraps our vector store and provides a simple search interface:

```python
from rag import Retriever

# Create retriever
retriever = Retriever(embedder_provider="mock")

# Load existing index or create new one
retriever.load_store("data/vector_store.json")
# OR
retriever.index_folder("data/documents")

# Retrieve relevant chunks
results = retriever.retrieve("What was the revenue?", top_k=3)

# Get formatted context for LLM
context = retriever.retrieve_as_context("What was the revenue?")
```

### Context Formatting

Retrieved chunks are formatted as context for the LLM:

```
[Document 1 - quarterly_report.md]
Revenue was $12.5 million in Q4...

[Document 2 - quarterly_report.md]
The Asia Pacific region showed 22% growth...
```

This context is passed to the Planner along with the user's goal.

### The RAG Agent

The `RAGAgent` combines retrieval and planning into one workflow:

```python
from rag import create_rag_agent

# Create agent with document access
agent = create_rag_agent(
    documents_folder="data/documents",
    vector_store_path="data/vector_store.json"
)

# Process a goal (retrieves context + creates plan)
result = agent.process_goal("Summarize the Q4 revenue")

# Result includes:
# - success: True/False
# - context: Retrieved document context
# - plan: The JSON execution plan
# - is_valid: Whether plan passed validation
```

### Complete RAG Flow

```
┌─────────────────────────────────────────────────────────────┐
│                     RAG AGENT FLOW                          │
└─────────────────────────────────────────────────────────────┘

   User Goal: "What was the Q4 revenue?"
                    │
                    ▼
   ┌────────────────────────────────────┐
   │           RETRIEVER                │
   │   Search vector store for          │
   │   relevant document chunks         │
   └────────────────────────────────────┘
                    │
                    ▼
   Retrieved Context:
   "Revenue: $12.5M... Growth: 15%..."
                    │
                    ▼
   ┌────────────────────────────────────┐
   │           PLANNER                  │
   │   Goal + Context → JSON Plan       │
   └────────────────────────────────────┘
                    │
                    ▼
   ┌────────────────────────────────────┐
   │           VALIDATOR                │
   │   Check plan is valid              │
   └────────────────────────────────────┘
                    │
                    ▼
   ✅ Valid Plan Ready for Execution
```

### Using the RAG Agent

```python
from rag import create_rag_agent

# Create and configure agent
agent = create_rag_agent(
    documents_folder="data/documents",     # Folder to index
    vector_store_path="data/vector_store.json",  # Save index here
    embedder="mock",         # or "openai" for real embeddings
    planner="mock"           # or "openai" for real LLM
)

# Process a goal
result = agent.process_goal(
    "Summarize the quarterly report and highlight key challenges"
)

if result["success"]:
    print("Plan:", result["plan"])
    print("Context used:", result["context"])
```

### Files Created in This Step

| File | Purpose |
|------|---------|
| `rag/retriever.py` | Retriever class for searching documents |
| `rag/rag_agent.py` | RAG Agent combining retrieval + planning |
| `rag/test_rag_agent.py` | Test script for RAG agent |

### Key Takeaways

- **RAG = Retrieval + Augmentation + Generation**
- **Retriever** searches the vector store for relevant chunks
- **Context formatting** prepares chunks for the LLM
- **RAG Agent** combines retrieval and planning into one step
- **Grounded responses** - LLM answers based on your actual documents

---

## Project Structure

```
ai_workflow_agent/
├── README.md                 ← This documentation file
├── config.py                 ← Project settings
├── main.py                   ← Entry point
├── schema.py                 ← JSON schema definition
│
├── validator/                ← Step 2: Validation
│   ├── __init__.py
│   └── validator.py
│
├── planner/                  ← Step 3: Planning
│   ├── __init__.py
│   ├── planner.py
│   └── prompts.py
│
├── rag/                      ← Steps 4-6: Document, Embedding & Retrieval
│   ├── __init__.py
│   ├── loader.py             ← Load documents
│   ├── chunker.py            ← Split into chunks
│   ├── ingest.py             ← Ingestion pipeline
│   ├── embeddings.py         ← Text → Vectors
│   ├── vector_store.py       ← Store & search
│   ├── retriever.py          ← Retrieval interface
│   ├── rag_agent.py          ← RAG-enabled agent
│   ├── test_rag_pipeline.py  ← Pipeline test
│   └── test_rag_agent.py     ← Agent test
│
├── tools/                    ← Step 7: Tool System
│   ├── __init__.py           ← Package exports
│   ├── base.py               ← Tool and ToolResult base classes
│   ├── registry.py           ← Tool registry
│   ├── file_tools.py         ← File operations
│   ├── calculator.py         ← Math calculations
│   ├── web_tools.py          ← Web/API tools (mock)
│   └── test_tools.py         ← Tool tests
│
├── executor/                 ← Step 8: Executor
│   ├── __init__.py           ← Package exports
│   ├── executor.py           ← Main executor engine
│   ├── robust_executor.py    ← Executor with error recovery
│   └── test_executor.py      ← Executor tests
│
├── memory/                   ← Step 9: Memory System
│   ├── __init__.py           ← Package exports
│   ├── base.py               ← Message and MemoryEntry classes
│   ├── short_term.py         ← Conversation history
│   ├── long_term.py          ← Persistent storage
│   ├── manager.py            ← Unified memory interface
│   └── test_memory.py        ← Memory tests
│
├── errors/                   ← Step 10: Error Handling
│   ├── __init__.py           ← Package exports
│   ├── base.py               ← Custom error classes
│   ├── retry.py              ← Retry with exponential backoff
│   ├── handler.py            ← Error handler and recovery
│   └── test_errors.py        ← Error handling tests
│
├── ui/                       ← Step 11: Web Interface
│   ├── __init__.py           ← Package exports
│   ├── app.py                ← Main Streamlit app
│   ├── components.py         ← Reusable UI components
│   └── agent_interface.py    ← Connects UI to backend
│
└── data/
    ├── documents/            ← Sample documents
    │   ├── quarterly_report.md
    │   └── test_document.txt
    ├── vector_store.json     ← Saved embeddings
    └── long_term_memory.json ← Persistent memory
```

---

## Step 7: Tool Design

> **Goal:** Define the interfaces for tools that the Executor will use to carry out the plan.

### What Are Tools?

**Tools are the hands of your agent.** The Planner decides *what* to do, but Tools *do the actual work*.

```
User Goal → Planner → JSON Plan → Validator → Executor → Result
                                                  ↑
                                             TOOLS HERE
```

| Component | Role | Analogy |
|-----------|------|---------|
| Planner | Decides what to do | Your brain |
| Validator | Checks the decision | Double-checking |
| **Tools** | **Performs actions** | **Your hands** |
| Executor | Runs the tools | Using your hands |

### Why a Standard Interface?

Without a standard interface, every tool would be different:

```python
# BAD: Every tool is different
def read_file(path):              # Different signature
def search_web(query, max=10):    # Different parameters
def calculate(expression):         # Different return format
```

With a standard interface, tools are predictable:

```python
# GOOD: Every tool follows the same pattern
class ReadFileTool(Tool):
    name = "read_file"
    def run(self, params):
        return ToolResult(success=True, output="...")
```

### The Tool Interface

Every tool must:
1. Have a **name** (matches ALLOWED_ACTIONS in config.py)
2. Have a **description** (for humans and LLMs)
3. Define **parameters** (what inputs it accepts)
4. Implement **run()** (does the actual work)
5. Return a **ToolResult** (standard format)

```python
from tools import Tool, ToolResult

class MyTool(Tool):
    name = "my_tool"
    description = "Does something useful"
    parameters = {
        "input": {"type": "string", "required": True}
    }
    
    def run(self, params):
        result = do_something(params["input"])
        return ToolResult(success=True, output=result)
```

### ToolResult

Every tool returns the same structure:

```python
class ToolResult:
    success: bool    # Did it work?
    output: any      # The result (if success)
    error: str       # Error message (if failed)
```

This consistency means the Executor always knows what to expect.

### Built-in Tools

| Tool | Name | Purpose |
|------|------|---------|
| `ReadFileTool` | `read_file` | Read contents of a file |
| `WriteFileTool` | `write_file` | Write content to a file |
| `ListFilesTool` | `list_files` | List files in a directory |
| `CalculatorTool` | `calculate` | Safe math evaluation |
| `WebSearchTool` | `search_web` | Search the web (mock) |
| `SendEmailTool` | `send_email` | Send email (mock) |
| `CallApiTool` | `call_api` | Make API calls (mock) |

### The Tool Registry

The registry is a "phone book" for tools:

```python
from tools import get_default_registry

registry = get_default_registry()

# List all available tools
print(registry.list_tools())
# ['read_file', 'write_file', 'list_files', 'calculate', ...]

# Execute a tool by name
result = registry.execute("calculate", {"expression": "2 + 2"})
print(result.output)  # 4

# Get tool schemas for LLM context
schemas = registry.get_schemas()
```

### Safety Features

**Calculator:** Uses restricted eval() that only allows math operations:
```python
# ✓ Allowed
calc({"expression": "sqrt(16)"})        # 4
calc({"expression": "(2 + 3) * 4"})     # 20

# ✗ Blocked
calc({"expression": "import os"})       # Error: Unsafe
calc({"expression": "__builtins__"})    # Error: Unsafe
```

**File Tools:** Check for file existence and permissions:
```python
# ✓ Success
reader({"path": "config.py"})           # Returns file contents

# ✗ Error handling
reader({"path": "nonexistent.txt"})     # Error: File not found
reader({"path": "/etc/shadow"})         # Error: Permission denied
```

### Config Synchronization

Tools are linked to `config.py` ALLOWED_ACTIONS:

```python
# config.py
ALLOWED_ACTIONS = [
    "read_file",    # ← Has tool: ReadFileTool
    "write_file",   # ← Has tool: WriteFileTool
    "calculate",    # ← Has tool: CalculatorTool
    "summarize",    # ← TODO: Not implemented yet
]
```

The test file validates this synchronization:
```bash
python tools/test_tools.py
```

### Using Tools

```python
from tools import get_default_registry

# Get the registry with all built-in tools
registry = get_default_registry()

# Example: Read a file
result = registry.execute("read_file", {"path": "config.py"})
if result.success:
    print(result.output)

# Example: Calculate
result = registry.execute("calculate", {"expression": "2**10"})
print(f"2^10 = {result.output}")  # 1024

# Example: Search web (mock)
result = registry.execute("search_web", {"query": "python"})
for item in result.output["results"]:
    print(f"- {item['title']}")
```

### Creating Custom Tools

To add a new tool:

1. Create a new file in `tools/` directory
2. Inherit from `Tool` base class
3. Register in `registry.py`
4. Add action to `config.py` ALLOWED_ACTIONS

```python
# tools/my_custom_tool.py
from tools.base import Tool, ToolResult

class MyCustomTool(Tool):
    name = "my_action"
    description = "Does something custom"
    parameters = {
        "input": {"type": "string", "required": True}
    }
    
    def run(self, params):
        # Your implementation here
        return ToolResult(success=True, output="Done!")
```

### Key Takeaways

- **Tools = Actions** - They perform the actual work
- **Standard interface** - Every tool follows the same pattern
- **ToolResult** - Consistent return format (success/output/error)
- **Registry** - Central place to look up and execute tools
- **Safety** - Tools validate inputs and handle errors gracefully
- **Config sync** - Tools must match ALLOWED_ACTIONS

---

## Step 8: Executor

> **Goal:** Build the engine that takes a validated JSON plan and executes each task using the tools.

### What Is the Executor?

The Executor is the **engine** of the agent:

```
User Goal → Planner → JSON Plan → Validator → EXECUTOR → Result
                                                  ↓
                                              Uses TOOLS
```

| Component | What It Does |
|-----------|-------------|
| Planner | Creates the plan |
| Validator | Checks the plan |
| **Executor** | **Runs the plan** |
| Tools | Perform individual actions |

### How the Executor Works

```
┌─────────────────────────────────────────────────────────────┐
│                    EXECUTOR FLOW                            │
└─────────────────────────────────────────────────────────────┘

   Validated Plan (JSON)
           │
           ▼
   ┌───────────────────┐
   │   For each task:  │
   │   1. Get action   │
   │   2. Get params   │
   │   3. Substitute   │──────▶ {{1_output}} → actual value
   │      variables    │
   │   4. Execute tool │──────▶ ToolRegistry.execute()
   │   5. Store result │
   └───────────────────┘
           │
           ▼
   ExecutionResult
   (success/failure + all outputs)
```

### Variable Substitution

Tasks can reference outputs from previous tasks:

```python
{
    "id": 1,
    "action": "calculate",
    "parameters": {"expression": "2 + 2"}
},
{
    "id": 2,
    "action": "calculate",
    "parameters": {"expression": "{{1_output}} * 10"}  # Uses task 1's output
}
```

Result: Task 1 outputs `4`, Task 2 calculates `4 * 10 = 40`

### Using the Executor

```python
from executor import Executor

# Create an executor
executor = Executor(verbose=True)

# Define a plan
plan = {
    "goal": "Do some calculations",
    "tasks": [
        {
            "id": 1,
            "action": "calculate",
            "description": "Calculate 2^8",
            "parameters": {"expression": "2 ** 8"}
        },
        {
            "id": 2,
            "action": "write_file",
            "description": "Save the result",
            "parameters": {
                "path": "result.txt",
                "content": "Answer: {{1_output}}"
            }
        }
    ]
}

# Execute the plan
result = executor.execute(plan)

# Check results
if result.success:
    print(f"All {result.total_tasks} tasks completed!")
else:
    print(f"Failed: {result.failed_tasks} tasks failed")

# Get specific task output
print(f"Task 1 output: {result.get_task_output(1)}")
```

### Execution Results

The executor returns detailed results:

```python
result = executor.execute(plan)

result.success          # True if all tasks succeeded
result.total_tasks      # Total number of tasks
result.successful_tasks # Number that succeeded
result.failed_tasks     # Number that failed
result.get_task_output(1)  # Get output from task 1
result.to_dict()        # Full report as dictionary
```

### Error Handling

Two modes of operation:

```python
# Stop on first error (default)
executor = Executor(stop_on_error=True)

# Continue even if a task fails
executor = Executor(stop_on_error=False)
```

With `stop_on_error=False`:
- All tasks are attempted
- Failed tasks are recorded
- Overall success is False if any task failed

### Complete Example: Multi-Step Workflow

```python
from executor import Executor

executor = Executor()

workflow = {
    "name": "data_processing",
    "goal": "Process data and save results",
    "tasks": [
        {
            "id": 1,
            "action": "list_files",
            "description": "Find all files",
            "parameters": {"path": "data/documents"}
        },
        {
            "id": 2,
            "action": "calculate",
            "description": "Compute a value",
            "parameters": {"expression": "100 * 1.15"}
        },
        {
            "id": 3,
            "action": "search_web",
            "description": "Search for info",
            "parameters": {"query": "python data processing"}
        },
        {
            "id": 4,
            "action": "write_file",
            "description": "Save summary",
            "parameters": {
                "path": "output/summary.txt",
                "content": "Computed value: {{2_output}}"
            }
        }
    ]
}

result = executor.execute(workflow)
print(f"Workflow {'completed' if result.success else 'failed'}")
```

### Key Takeaways

- **Executor = Engine** - Runs validated plans step by step
- **Uses Tool Registry** - Looks up and executes tools by action name
- **Variable Substitution** - `{{1_output}}` references previous task outputs
- **Execution Report** - Detailed tracking of success/failure
- **Error Modes** - Can stop on error or continue

---

## Step 9: Memory

> **Goal:** Add memory so the agent can remember context across interactions.

### Why Memory Matters

Without memory, every request starts fresh:

```
WITHOUT MEMORY:
User: "What's 2 + 2?"     → Agent: "4"
User: "Add 10 to that"    → Agent: "Add 10 to what?" ❌

WITH MEMORY:
User: "What's 2 + 2?"     → Agent: "4" (remembers this)
User: "Add 10 to that"    → Agent: "14" ✅ (knows "that" = 4)
```

### Types of Memory

| Type | Duration | Storage | Example |
|------|----------|---------|---------|
| **Short-term** | Current session | RAM (list) | "You just asked about sales" |
| **Long-term** | Forever | Disk (JSON) | "User prefers JSON format" |

### Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    MEMORY SYSTEM                            │
└─────────────────────────────────────────────────────────────┘

   ┌─────────────────────┐    ┌─────────────────────┐
   │   SHORT-TERM        │    │   LONG-TERM         │
   │   (RAM)             │    │   (JSON file)       │
   │                     │    │                     │
   │  - Recent messages  │    │  - User preferences │
   │  - Last N turns     │    │  - Important facts  │
   │  - Current session  │    │  - Past summaries   │
   │                     │    │                     │
   │  ❌ Lost on restart │    │  ✅ Persists forever│
   └─────────────────────┘    └─────────────────────┘
              │                         │
              └───────────┬─────────────┘
                          │
                          ▼
                 ┌─────────────────┐
                 │  MEMORY MANAGER │
                 │  (unified API)  │
                 └─────────────────┘
```

### Using the Memory Manager

```python
from memory import MemoryManager

# Create manager
manager = MemoryManager()

# Track conversation (short-term)
manager.add_user_message("What is 2 + 2?")
manager.add_assistant_message("4")

# Store important facts (long-term)
manager.remember("user_name", "Alice", importance=8)
manager.remember("budget", "$50,000", importance=9)

# Recall facts later
name = manager.recall("user_name")  # "Alice"

# Get full context for LLM prompt
context = manager.get_full_context()
```

### Short-term Memory

Stores recent conversation history:

```python
from memory import ShortTermMemory

memory = ShortTermMemory(max_messages=20)

# Add messages
memory.add_user_message("Hello!")
memory.add_assistant_message("Hi! How can I help?")

# Get context for LLM
context = memory.get_context_for_llm()
# Returns:
# "Previous conversation:
#  User: Hello!
#  Assistant: Hi! How can I help?"
```

Features:
- **Fixed-size buffer** - Automatically drops oldest messages
- **Role tracking** - User, Assistant, System messages
- **Timestamp tracking** - When each message was sent

### Long-term Memory

Stores persistent information:

```python
from memory import LongTermMemory

memory = LongTermMemory("data/long_term_memory.json")

# Store memories
memory.store("user_name", "Alice", category="user_info", importance=8)
memory.store("api_key", "secret123", category="config", importance=10)

# Retrieve memories
name = memory.get("user_name")  # "Alice"

# Get by category
user_info = memory.get_by_category("user_info")

# Get important memories
important = memory.get_important(min_importance=7)
```

Features:
- **Auto-save** - Saves to JSON after every change
- **Categories** - Organize memories by type
- **Importance** - Rank memories 1-10
- **Access tracking** - Know what's used frequently

### Context Building for LLM

The MemoryManager combines both memory types for LLM prompts:

```python
manager = MemoryManager()

# After some conversation and stored facts...
context = manager.get_full_context()

# Returns:
"""
Remembered information:
- user_name: Alice
- budget: $50,000

Previous conversation:
User: What is our budget?
Assistant: Your budget is $50,000
User: Can we increase it?
"""
```

This context is passed to the Planner for better responses.

### Memory in the Agent Flow

```
User: "What was the revenue I mentioned earlier?"
           │
           ▼
┌─────────────────────────────┐
│     MEMORY MANAGER          │
│                             │
│  Short-term: conversation   │
│  Long-term: "revenue: $2M"  │
│                             │
│  → Context for LLM          │
└─────────────────────────────┘
           │
           ▼
┌─────────────────────────────┐
│     PLANNER                 │
│  (has context from memory)  │
│  → "You mentioned $2M"      │
└─────────────────────────────┘
```

### Key Takeaways

- **Short-term** = Conversation history (RAM, lost on restart)
- **Long-term** = Persistent facts (JSON file, survives restart)
- **MemoryManager** = Unified interface for both
- **Context building** = Format memories for LLM prompts
- **Importance ranking** = Prioritize what to remember

---

## Step 10: Failure Handling

### What Is Failure Handling?

When your agent runs tasks, things can go wrong:
- **Network timeout** → API call fails
- **File not found** → Can't read a file
- **Rate limit** → Too many API calls
- **Invalid response** → LLM returns garbage

**Failure handling** means:
1. **Detect** when something goes wrong
2. **Retry** if it makes sense (maybe it was temporary)
3. **Recover** gracefully if retry doesn't work
4. **Report** what happened so you can debug

### Why Not Just Let It Crash?

Without error handling:
```
Task 1: ✓ Success
Task 2: ✓ Success  
Task 3: ✗ Network Error → CRASH! Everything lost!
```

With error handling:
```
Task 1: ✓ Success
Task 2: ✓ Success
Task 3: ✗ Network Error → Retry 1... Retry 2... ✓ Success!
Task 4: ✓ Success
```

### Error Types

We create custom error classes for different failure types:

| Error Type | Description | Retryable? |
|------------|-------------|------------|
| `ValidationError` | Invalid input (bad JSON, missing field) | ❌ No |
| `PlanningError` | LLM failed to create valid plan | ✅ Yes (LLM varies) |
| `ExecutionError` | Task failed during execution | ⚠️ Depends |
| `ToolError` | Tool failed to run | ⚠️ Depends |
| `RetryableError` | Explicitly temporary error | ✅ Yes |
| `FatalError` | Unrecoverable error | ❌ No |

### Error Hierarchy

```
AgentError (base class)
    ├── ValidationError
    ├── PlanningError
    ├── ExecutionError
    ├── ToolError
    ├── RetryableError
    └── FatalError
```

All our errors inherit from `AgentError`, so you can:
- Catch all agent errors: `except AgentError`
- Catch specific ones: `except ValidationError`

### What Is Exponential Backoff?

Instead of retrying immediately (which might hammer a failing server):

```
Attempt 1: FAIL
    └── wait 1s ──→ Attempt 2: FAIL
                       └── wait 2s ──→ Attempt 3: FAIL
                                          └── wait 4s ──→ Attempt 4: SUCCESS! ✓
```

Each retry waits **twice as long** as the previous one.

**Formula**: `delay = base_delay × (2 ^ attempt_number)`

| Attempt | Delay |
|---------|-------|
| 1 | 1 second |
| 2 | 2 seconds |
| 3 | 4 seconds |
| 4 | 8 seconds |
| 5 | 16 seconds |

### Recovery Strategies

When an error occurs, we choose a recovery strategy:

| Strategy | Description | When to Use |
|----------|-------------|-------------|
| `RETRY` | Try the same operation again | Temporary failures (network, timeout) |
| `SKIP` | Skip this task, continue with others | Non-critical task failed |
| `ABORT` | Stop everything | Fatal error, too many failures |
| `FALLBACK` | Use an alternative approach | Have a backup method |

### Decision Flow

```
Error Occurs
     │
     ▼
┌─────────────┐
│ Is it       │──YES──→ RETRY with backoff
│ retryable?  │
└─────────────┘
     │ NO
     ▼
┌─────────────┐
│ Is it       │──YES──→ ABORT (stop everything)
│ fatal?      │
└─────────────┘
     │ NO
     ▼
┌─────────────┐
│ Has         │──YES──→ Use FALLBACK
│ fallback?   │
└─────────────┘
     │ NO
     ▼
   SKIP task
```

### Files Created

| File | Purpose |
|------|---------|
| `errors/__init__.py` | Package exports |
| `errors/base.py` | Error classes: `ValidationError`, `RetryableError`, etc. |
| `errors/retry.py` | `retry_with_backoff()`, `RetryConfig`, `simple_retry()` |
| `errors/handler.py` | `ErrorHandler`, `RecoveryStrategy` |
| `errors/test_errors.py` | Tests for all error handling |
| `executor/robust_executor.py` | Executor with built-in error recovery |

### Code Example: Custom Errors

```python
from errors.base import (
    ValidationError,
    RetryableError,
    FatalError,
    is_retryable
)

# Validation error - not retryable
try:
    raise ValidationError(
        "Invalid action type",
        field="action",
        value="delete_everything"
    )
except ValidationError as e:
    print(f"Field: {e.field}")       # "action"
    print(f"Retryable: {is_retryable(e)}")  # False

# Retryable error - should retry
try:
    raise RetryableError(
        "API rate limit exceeded",
        retry_after=5,
        max_retries=3
    )
except RetryableError as e:
    print(f"Wait: {e.retry_after}s")  # 5
    print(f"Retryable: {is_retryable(e)}")  # True

# Fatal error - stop everything
try:
    raise FatalError("Invalid API key", should_abort=True)
except FatalError as e:
    print(f"Abort: {e.should_abort}")  # True
```

### Code Example: Retry with Backoff

```python
from errors.retry import retry_with_backoff, RetryConfig

# Function that might fail
def flaky_api_call():
    # This might raise ConnectionError sometimes
    response = call_external_api()
    return response

# Configure retry behavior
config = RetryConfig(
    max_retries=3,      # Try 3 more times after first failure
    base_delay=1.0,     # Start with 1 second delay
    max_delay=30.0,     # Never wait more than 30 seconds
)

# Execute with retry
result = retry_with_backoff(flaky_api_call, config=config)

if result.success:
    print(f"Got result: {result.value}")
    print(f"Took {result.attempts} attempts")
else:
    print(f"Failed after {result.attempts} attempts")
    print(f"Last error: {result.final_error}")
```

### Code Example: Error Handler

```python
from errors.handler import ErrorHandler, RecoveryStrategy

# Create handler with limits
handler = ErrorHandler(
    max_total_errors=10,        # Stop after 10 total errors
    max_consecutive_errors=3,   # Stop after 3 errors in a row
)

# Handle an error
try:
    risky_operation()
except Exception as e:
    strategy = handler.handle(e, task_id="task_1")
    
    if strategy == RecoveryStrategy.RETRY:
        # Try again
        pass
    elif strategy == RecoveryStrategy.SKIP:
        # Skip this task
        pass
    elif strategy == RecoveryStrategy.ABORT:
        # Stop everything
        pass

# Get error summary
summary = handler.get_error_summary()
print(f"Total errors: {summary['total_errors']}")
print(f"By type: {summary['errors_by_type']}")
```

### Code Example: Robust Executor

```python
from executor.robust_executor import RobustExecutor

# Create executor with error handling
executor = RobustExecutor(
    max_errors=10,
    max_consecutive_errors=3,
    verbose=True
)

# Execute a plan
result = executor.execute(plan)

# Check results
if result.success:
    print("All tasks completed!")
else:
    print(f"Failed: {result.failed_tasks} tasks failed")
    
# See what errors occurred
error_summary = executor.get_error_summary()
```

### The Two Executors

| Feature | `Executor` | `RobustExecutor` |
|---------|-----------|------------------|
| Basic execution | ✅ | ✅ |
| Stop on error option | ✅ | ✅ |
| Automatic retry | ❌ | ✅ |
| Recovery strategies | ❌ | ✅ |
| Error tracking | ❌ | ✅ |
| Fallback support | ❌ | ✅ |

Use `Executor` for simple cases, `RobustExecutor` for production.

### Key Takeaways

- **Custom errors** = Know exactly what failed and why
- **is_retryable()** = Helper to check if we should retry
- **Exponential backoff** = Wait longer each retry (don't hammer failing services)
- **Recovery strategies** = RETRY, SKIP, ABORT, or FALLBACK
- **ErrorHandler** = Tracks errors, enforces limits, chooses strategies
- **RobustExecutor** = Executor + all error handling built in

---

## Step 11: Simple UI (Streamlit)

### What Is Streamlit?

**Streamlit** is a Python library that turns Python scripts into web apps with minimal code.

Why Streamlit?
- No HTML/CSS/JavaScript needed
- Pure Python
- Perfect for prototypes and internal tools
- Great for AI/ML applications

**Example - A complete app in 3 lines:**
```python
import streamlit as st
name = st.text_input("Your name:")
st.write(f"Hello, {name}!")
```

### UI Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     STREAMLIT APP                           │
│                       (app.py)                              │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                  CHAT INTERFACE                      │   │
│  │  User: "Calculate 25 * 4"                           │   │
│  │  Assistant: "✅ Result: 100"                        │   │
│  │  User: "List files in current directory"           │   │
│  │  Assistant: "✅ Found 5 files..."                   │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                  │
│                          ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              AGENT INTERFACE                         │   │
│  │         (agent_interface.py)                        │   │
│  │                                                      │   │
│  │   Connects UI to: Planner → Executor → Memory       │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### Files Created

| File | Purpose |
|------|---------|
| `ui/__init__.py` | Package initialization |
| `ui/app.py` | Main Streamlit app with chat interface |
| `ui/components.py` | Reusable UI components |
| `ui/agent_interface.py` | Connects UI to backend (Planner, Executor, Memory) |

### The Agent Interface Pattern

Instead of the UI knowing about all internal components:

```python
# ❌ BAD: UI talks to everything directly
planner = Planner()
plan = planner.create_plan(...)
validator.validate(plan)
executor = Executor()
result = executor.execute(plan)
memory.store(...)
```

We use a single interface:

```python
# ✅ GOOD: UI talks to one interface
agent = AgentInterface()
response = agent.process_message("Analyze sales data")
print(response.message)
```

### Code Example: AgentInterface

```python
from ui.agent_interface import AgentInterface

# Create agent (uses mock LLM by default)
agent = AgentInterface(use_mock=True)

# Process a message
response = agent.process_message("Calculate 15 * 7")
print(response.message)  # "✅ Result: 105"

# Store facts in memory
agent.store_fact("budget", "$50,000")

# Recall facts
budget = agent.recall_fact("budget")  # "$50,000"

# Get conversation history
history = agent.get_conversation_history()

# Clear conversation
agent.clear_conversation()
```

### Code Example: Streamlit Components

```python
import streamlit as st
from ui.components import (
    display_message,
    display_plan,
    display_result
)

# Display a chat message
display_message("user", "Hello!")
display_message("assistant", "Hi there!")

# Display a plan in an expandable section
display_plan(plan_dict)

# Display execution results
display_result(result_dict)
```

### Running the UI

```bash
cd ai_workflow_agent
streamlit run ui/app.py
```

Then open http://localhost:8501 in your browser.

### Streamlit Key Concepts

| Concept | Description |
|---------|-------------|
| `st.session_state` | Persist data between reruns |
| `st.chat_message` | Create chat bubbles |
| `st.chat_input` | Input box at bottom of page |
| `st.sidebar` | Side panel for controls |
| `st.expander` | Collapsible sections |
| `st.spinner` | Loading indicator |

### Session State

Streamlit reruns the entire script on every interaction. Use `session_state` to persist data:

```python
# Initialize once
if "agent" not in st.session_state:
    st.session_state.agent = AgentInterface()

# Now agent persists between reruns
st.session_state.agent.process_message("Hello")
```

### UI Flow

```
1. User types message
        │
        ▼
2. Streamlit reruns script
        │
        ▼
3. Message stored in session_state
        │
        ▼
4. AgentInterface.process_message()
        │
        ├── Planner creates plan
        ├── Validator checks plan
        ├── Executor runs tasks
        └── Memory stores context
        │
        ▼
5. Response displayed in chat
```

### Key Takeaways

- **Streamlit** = Python → Web app in minutes
- **AgentInterface** = Single entry point for all agent operations
- **session_state** = Persist data between reruns
- **Components** = Reusable UI building blocks
- **Mock mode** = Test without API keys

---

## How to Run

### Prerequisites

- Python 3.8+
- Streamlit (for UI): `pip install streamlit`

### Running the Main Application

```bash
cd ai_workflow_agent
python main.py
```

### Running the Web UI

```bash
cd ai_workflow_agent
streamlit run ui/app.py
```

### Running Individual Tests

```bash
# Test the validator
python validator/validator.py

# Test the planner
python planner/planner.py

# Test document loading
python rag/loader.py

# Test chunking
python rag/chunker.py

# Test complete RAG pipeline
python rag/test_rag_pipeline.py

# Test tools
python tools/test_tools.py

# Test executor
python executor/test_executor.py

# Test memory system
python memory/test_memory.py

# Test error handling
python errors/test_errors.py
```

### Optional: Install Real Embeddings

```bash
# For PDF support
pip install PyPDF2

# For OpenAI embeddings (requires API key)
pip install openai

# For free local embeddings
pip install sentence-transformers
```

---

## Next Steps

Steps still to be implemented:

| Step | Topic | Status |
|------|-------|--------|
| 6 | Retrieval (RAG) - Connect search to planner | ✅ Complete |
| 7 | Tool Design - Define tool interfaces | ✅ Complete |
| 8 | Executor - Run plans step by step | ✅ Complete |
| 9 | Memory - Short-term and long-term | ✅ Complete |
| 10 | Failure Handling - Retry and recover | ✅ Complete |
| 11 | Simple UI - Streamlit interface | ✅ Complete |
| 12 | Deployment - Local and cloud | 🔜 Next |
| 13 | Final Recap - Complete system review | ⏳ Pending |

---

## License

This project is for educational purposes.

---

*Last updated: December 2024*

