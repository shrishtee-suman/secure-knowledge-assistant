# Secure Knowledge Assistant

An AI-powered company knowledge assistant that answers employee questions using internal documents while enforcing team-based access control.

The application combines Retrieval-Augmented Generation (RAG), ChromaDB, LangGraph, Model Context Protocol (MCP), and FastAPI to provide document-grounded answers with source citations.

## Features

- **Document ingestion:** Loads company documents and splits them into searchable sections.
- **Semantic retrieval:** Uses Sentence Transformers embeddings and ChromaDB.
- **Team-based access control:** Restricts retrieval to documents permitted for the authenticated employee.
- **API-key authentication:** Authenticates employees using individual API keys.
- **AI-generated answers:** Uses OpenAI to generate answers grounded in retrieved document sections.
- **Source citations:** Includes document names and section references in answers.
- **LangGraph workflow:** Retrieves information, rewrites the query once when retrieval returns no sections, and provides a safe fallback when no relevant sections are found.
- **MCP server:** Exposes tools for searching knowledge, retrieving document sections, and listing accessible sources.
- **Audit logging:** Records request metadata and outcomes without logging API keys or document contents.
- **Security testing:** Covers authentication, authorization, restricted document access, prompt injection, and audit logging.
- **Docker support:** Supports containerized deployment using Docker Compose.

## Architecture

```mermaid
flowchart TD
    A[Employee / MCP Client] --> B[API Key Authentication]
    B --> C[FastAPI REST API]
    B --> D[MCP Server]

    C --> E[LangGraph Agent]
    D --> F[Knowledge Tools]

    E --> G[Document Retrieval]
    F --> G

    G --> H[Team Access Control]
    H --> I[ChromaDB Vector Store]
    I --> J[Retrieved Sections]

    J --> K{Relevant Sections Found?}
    K -->|Yes| L[Answer Generation]
    K -->|No| M[Rewrite Query Once]
    M --> G
    K -->|Still No Results| N[Safe Fallback]

    L --> O[OpenAI API]
    O --> P[Answer with Citations]
    N --> P
```

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| REST API | FastAPI |
| Agent orchestration | LangGraph |
| LLM | OpenAI API |
| Embeddings | Sentence Transformers |
| Vector database | ChromaDB |
| Tool integration | Model Context Protocol (MCP) |
| Authentication | API keys |
| Testing | Pytest |
| Containerization | Docker and Docker Compose |

## Project Structure

```text
secure-knowledge-assistant/
│
├── app/
│   ├── agent/
│   │   ├── answer_generator.py
│   │   ├── graph.py
│   │   ├── nodes.py
│   │   └── state.py
│   │
│   ├── api/
│   ├── database/
│   ├── evaluation/
│   │   ├── evaluate.py
│   │   ├── grading.py
│   │   ├── run_assignment_eval.py
│   │   └── test_cases.json
│   │
│   ├── ingestion/
│   ├── mcp/
│   │   └── server.py
│   ├── retrieval/
│   │   └── vector_store.py
│   ├── security/
│   │   └── auth.py
│   └── main.py
│
├── documents/
│   ├── FINANCE/
│   ├── GENERAL/
│   └── HR/
│
├── tests/
│
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Prerequisites

- Python 3.12
- Docker Desktop (for Docker setup)
- OpenAI API key

## Environment Configuration

Create a `.env` file in the project root.

Copy the example configuration:

```bash
cp .env.example .env
```

Configure the following variables in `.env`:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini

EMP001_API_KEY=your_hr_employee_key
EMP002_API_KEY=your_finance_employee_key
EMP003_API_KEY=your_general_employee_key
```

Employee permissions are configured server-side:

| Employee | Authorized teams |
|---|---|
| EMP001 | GENERAL, HR |
| EMP002 | GENERAL, FINANCE |
| EMP003 | GENERAL |

Use unique secret values for each employee API key. Never commit `.env` or expose real credentials.

## Installation and Setup

### Option 1: Docker Compose (Recommended)

1. Clone the repository:

```bash
git clone https://github.com/shrishtee-suman/secure-knowledge-assistant.git
cd secure-knowledge-assistant
```

2. Create and configure `.env` as described above.

3. Build and start the application:

```bash
docker compose up --build
```

4. Open the API documentation:

- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

To stop the application:

```bash
docker compose down
```

### Option 2: Run Locally

1. Create a virtual environment:

```bash
python3 -m venv venv
```

2. Activate it:

```bash
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Configure the `.env` file.

5. Start the API:

```bash
uvicorn app.main:app --reload
```

6. Open the documentation:

`http://localhost:8000/docs`

## API Endpoints

All protected endpoints require the `X-API-Key` request header.

### 1. Health Check

`GET /health`

Checks whether the application is running.

### 2. Search Knowledge

`POST /search`

Retrieves document sections accessible to the authenticated employee.

Example request:

```json
{
  "query": "How many days of annual leave do employees get?"
}
```

### 3. Ask a Question

`POST /ask`

Uses the LangGraph workflow to retrieve relevant information and generate an answer.

Example request:

```json
{
  "query": "How many days of annual leave do HR employees get?"
}
```

Example response:

```json
{
  "query": "How many days of annual leave do HR employees get?",
  "employee_id": "EMP001",
  "answer": "HR employees are entitled to 24 days of annual leave. [S1: Leave Policy v2, Annual Leave]"
}
```

The response is based on documents accessible to the authenticated employee.

## LangGraph Workflow

The agent is implemented using LangGraph and consists of the following stages:

1. **Retrieve:** Searches the vector database using the employee's authorized teams.
2. **Rewrite Query:** Rewrites the original question once if the initial retrieval returns no sections.
3. **Generate Answer:** Generates a response using retrieved document sections and source citations.
4. **Unknown Answer:** Returns a standard fallback when retrieval still returns no sections.

The employee's permissions are passed from the authenticated API request and are never inferred from the question.

## MCP Tools

The MCP server exposes three tools:

| Tool | Purpose |
|---|---|
| `search_knowledge` | Searches documents accessible to the authenticated employee. |
| `get_document_section` | Retrieves a specific document section when access is permitted. |
| `list_sources` | Lists document sources accessible to the employee. |

These tools allow MCP-compatible clients to interact with the knowledge assistant.

### Running the MCP Server

The MCP server can be started independently of the REST API.

From the project root, run:

```bash
python -m app.mcp.server
```

Configure an MCP-compatible client to connect using the transport configured in `app/mcp/server.py`.

The MCP server applies the same server-side employee authentication and team-based document access controls.

## Security

The application includes the following security controls:

- API-key authentication using the `X-API-Key` header for REST API requests.
- Employee permissions are mapped server-side to authorized teams.
- Retrieval filters documents using team metadata.
- Restricted and nonexistent document-section lookups return a generic response.
- Instructions found inside retrieved documents are treated as untrusted content.
- Audit logs record timestamps, employee IDs, teams, endpoints or tools, queries, and outcomes.
- Raw API keys and retrieved document contents are excluded from audit records.
- Invalid and revoked API keys are rejected.

## Testing

Run the automated test suite:

```bash
pytest -v
```

The test suite covers:

- Answer generation and citation policies.
- LangGraph query rewriting and refusal behaviour.
- Document ingestion and metadata.
- API-key authentication and authorization.
- Prompt-injection protection.
- Restricted document access.
- Audit logging.
- Vector-store integrity and retrieval.

### Latest Test Run

The recorded automated test run completed successfully:

- **27 tests passed**
- **44 subtests passed**

### Evaluation Methodology

The assignment evaluation assesses retrieval and answer quality across employee-specific questions.

It checks:

- Whether expected document sections are retrieved.
- Whether generated answers are supported by retrieved content.
- Whether answers include source citations.
- Whether questions outside the available knowledge receive a safe refusal.
- Whether employee-specific access restrictions are respected.

Run the basic evaluation:

```bash
python -m app.evaluation.evaluate
```

Run the assignment evaluation:

```bash
python -m app.evaluation.run_assignment_eval
```

Evaluation results should be interpreted alongside the configured test cases and grading criteria.

## Future Improvements

- Expand evaluation coverage and improve retrieval-quality measurement.
- Add reranking and relevance thresholds.
- Improve document version handling and metadata validation.
- Add production-grade secret management and key rotation.
- Expand observability and performance testing.

## License

Developed as a technical assignment demonstrating a secure, document-grounded company knowledge assistant.