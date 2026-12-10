# Secure Knowledge Assistant

An AI-powered company knowledge assistant that answers employee questions using internal documents while enforcing team-based access control. It retrieves relevant document sections, generates answers grounded in the retrieved content, and includes source citations.

## Features

- **Semantic search:** Retrieves relevant document sections using vector embeddings and ChromaDB.
- **Team-based access control:** Employees can access only documents permitted for their teams.
- **AI-powered answers:** Uses OpenAI to generate concise answers based on retrieved documents.
- **Source citations:** Answers include document names and section references.
- **MCP server:** Exposes knowledge tools for use by MCP-compatible clients.
- **REST API:** Provides `/search` and `/ask` endpoints through FastAPI.
- **Evaluation:** Measures retrieval accuracy and answer keyword accuracy.
- **Docker support:** Runs the application using Docker Compose.

## Architecture

```mermaid
flowchart TD
    A[Employee / MCP Client] --> B[Authentication]
    B --> C[FastAPI REST API]
    B --> D[MCP Server]
    C --> E[Knowledge Retrieval]
    D --> E
    E --> F[Team Access Filter]
    F --> G[ChromaDB Vector Store]
    G --> H[Retrieved Document Sections]
    H --> I[LangGraph / Answer Generation]
    I --> J[OpenAI API]
    J --> K[Answer with Citations]
    K --> L[Employee]
```

## Technology Stack

- Python
- FastAPI
- OpenAI API
- LangGraph
- Model Context Protocol (MCP)
- ChromaDB
- Sentence Transformers
- Docker and Docker Compose

## Project Structure

```text
secure-knowledge-assistant/
│
├── app/
│   ├── agent/
│   │   └── answer_generator.py
│   ├── api/
│   ├── database/
│   ├── evaluation/
│   │   ├── evaluate.py
│   │   └── test_cases.json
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
├── chroma_db/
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
- Docker Desktop
- OpenAI API key

## Configuration

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini
```

Do not commit your `.env` file or expose your API key.

## Installation and Setup

### Option 1: Run using Docker (Recommended)

1. Clone the repository:

```bash
git clone https://github.com/shrishtee-suman/secure-knowledge-assistant
cd secure-knowledge-assistant
```

2. Create the environment file:

```bash
cp .env.example .env
```

3. Add your OpenAI API key to `.env`.

4. Build and start the application:

```bash
docker compose up --build
```

5. Access the API:

- API base URL: http://localhost:8000
- Swagger documentation: http://localhost:8000/docs
- Health check: http://localhost:8000/health

To stop the application:

```bash
docker compose down
```

### Option 2: Run locally

1. Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure the `.env` file with your OpenAI API key.

4. Start the application:

```bash
uvicorn app.main:app --reload
```

5. Open http://localhost:8000/docs.

## API Usage

The application provides the following endpoints.

### 1. Health Check

**GET** `/health`

Checks whether the application is running.

Example response:

```json
{
  "status": "healthy",
  "application": "Secure Knowledge Assistant"
}
```

### 2. Search Knowledge

**POST** `/search`

Retrieves relevant document sections accessible to the authenticated employee.

Example request:

```json
{
  "query": "How many days of leave can employees take?"
}
```

### 3. Ask a Question

**POST** `/ask`

Generates an answer using retrieved company documents.

Example request:

```json
{
  "query": "How many days of leave can employees take?"
}
```

Example response:

```json
{
  "query": "How many days of leave can employees take?",
  "answer": "Employees are entitled to 20 days of annual paid leave [S1: employee_handbook.txt, Section 2: Leave Policy]."
}
```

Authentication headers must be supplied as configured in the application.

## MCP Tools

The MCP server exposes three tools:

| Tool | Description |
|---|---|
| `search_knowledge` | Searches company documents accessible to an employee. |
| `get_document_section` | Retrieves a specific document section if access is permitted. |
| `list_sources` | Lists available document sources for an employee. |

These tools allow MCP-compatible clients to interact with the company knowledge base.

## Evaluation

The evaluation module is located in:

`app/evaluation/`

It uses predefined test cases from `test_cases.json` to measure:

- **Retrieval accuracy:** Whether the expected document section is retrieved.
- **Answer accuracy:** Whether the generated answer contains the expected answer keywords.

Run the evaluation:

```bash
python -m app.evaluation.evaluate
```

The evaluation script prints individual test results and an overall accuracy summary.

## Security Considerations

- Document retrieval is filtered by authorized team metadata.
- Employees should not receive restricted document content.
- Missing and inaccessible document sections return a generic response.
- API credentials must be stored in environment variables.
- Audit logging should record requests and outcomes without exposing API keys or restricted document content.

**Note:** The current employee-header authentication mapping is a development implementation. A production deployment should use verified API-key authentication and derive employee permissions from the authenticated identity.

## Future Improvements

- Expand the evaluation dataset with additional test cases.
- Improve retrieval ranking and relevance thresholds.
- Add more comprehensive automated security tests.
- Integrate the MCP server with additional enterprise clients.
- Introduce production-grade authentication and authorization.

## License

This project was developed as a technical assignment for a secure, document-grounded company knowledge assistant.