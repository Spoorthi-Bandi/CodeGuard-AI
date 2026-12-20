# 🛡️ CodeGuard AI – AI-Powered CI/CD Failure Analyzer

**CodeGuard AI** is an AI-powered code failure analysis and repair system that helps developers identify errors in Python projects, generate code patches, review proposed fixes, and validate repairs through automated testing.

The system combines Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), static source-code analysis, and Docker-based test execution to create an iterative debugging workflow.

## 🚀 Live Demo

- **Frontend:** https://codeguard-ai-frontend-zdoq.onrender.com
- **Backend API:** https://codeguard-ai-backend-1mo1.onrender.com
- **API Documentation:** https://codeguard-ai-backend-1mo1.onrender.com/docs

> Note: The cloud deployment is a lightweight demonstration. Some capabilities, including local Ollama inference, RAG, and Docker-based test execution, are designed for the local environment and may require additional cloud infrastructure to operate.

## ✨ Key Features

- **Automated Failure Analysis:** Upload a Python project ZIP and its CI/CD failure log to identify errors.
- **AI-Powered Fix Generation:** Uses an LLM to generate potential code corrections.
- **RAG-Based Knowledge Retrieval:** Retrieves similar historical failure examples to support fix generation.
- **Patch Preview:** Displays proposed code changes before applying them.
- **Human-in-the-Loop Approval:** Allows users to approve or reject generated patches.
- **Isolated Test Execution:** Uses Docker to execute tests in an isolated environment in the local deployment.
- **Iterative Repair:** Re-analyzes remaining failures using fresh test logs and generates subsequent patches.
- **Working Copy Management:** Applies approved changes to a separate working copy instead of modifying the original uploaded project.
- **Automated Validation:** Checks whether the generated fixes resolve the reported test failures.

## 🏗️ System Architecture

```text
                User
                  |
                  v
        Streamlit Frontend
                  |
                  v
           FastAPI Backend
                  |
                  v
         Project & Log Analysis
                  |
          +-------+-------+
          |               |
          v               v
     Source Code      Failure Log
       Analysis         Parsing
          |               |
          +-------+-------+
                  |
                  v
           RAG Retrieval
                  |
                  v
           LLM Fix Generator
                  |
                  v
            Patch Preview
                  |
                  v
          User Approval
                  |
                  v
          Apply Approved Fix
                  |
                  v
          Docker Test Runner
                  |
                  v
           Test Validation
                  |
          +-------+-------+
          |               |
       All Tests       Failures
        Passed         Remaining
          |               |
          v               v
       Complete      Next Repair
                      Iteration
```

## 🔄 How It Works

1. **Upload:** The user uploads a ZIP file containing the Python project and a CI/CD failure log.
2. **Analyze:** The backend parses the failure log and identifies relevant source-code locations.
3. **Retrieve:** The RAG component searches for similar historical failure examples.
4. **Generate:** The LLM generates potential fixes for identified failures.
5. **Review:** The system presents patch previews for user approval or rejection.
6. **Apply:** Approved patches are applied to a separate working copy.
7. **Validate:** The Docker test runner executes the project's tests.
8. **Iterate:** If failures remain, the system analyzes the new test logs and prepares another repair iteration.
9. **Complete:** The workflow reports whether all tests pass or further repair is required.

## 🧰 Technology Stack

| Component | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Backend | FastAPI |
| LLM | Qwen 2.5 1.5B |
| LLM Runtime | Ollama (local deployment) |
| RAG | LangChain, ChromaDB |
| Embeddings | Sentence Transformers |
| Machine Learning | Scikit-learn |
| Code Execution | Docker |
| API Communication | REST API |
| Deployment | Render |
| Version Control | Git, GitHub |

## 📂 Project Structure

```text
CodeGuard-AI/
│
├── backend/
│   └── main.py
│
├── frontend/
│   └── app.py
│
├── src/
│   ├── log_parser/
│   ├── rag/
│   ├── llm/
│   ├── validation/
│   └── ...
│
├── datasets/
│   └── raw/
│
├── data/
│   ├── processed/
│   └── chroma_db/
│
├── docker/
│   └── Dockerfile
│
├── experiments/
│
├── requirements.txt
└── README.md
```

## ⚙️ Local Installation and Setup

### Prerequisites

- Python 3.10
- Git
- Docker Desktop
- Ollama

### 1. Clone the repository

```bash
git clone https://github.com/Spoorthi-Bandi/CodeGuard-AI.git

cd CodeGuard-AI
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up Ollama

Install Ollama and download the model:

```bash
ollama pull qwen2.5:1.5b
```

Start the model:

```bash
ollama run qwen2.5:1.5b
```

Keep Ollama running while using the application.

### 5. Start the FastAPI backend

Open a terminal:

```bash
uvicorn backend.main:app --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 6. Start the Streamlit frontend

Open another terminal:

```bash
streamlit run frontend/app.py
```

The application will open in your browser.

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Backend home |
| GET | `/health` | Health check |
| POST | `/analyze` | Analyze project and failure log |
| POST | `/patch-preview/{analysis_id}` | Generate patch preview |
| POST | `/patch-decision/{analysis_id}/{patch_number}` | Approve or reject a patch |
| POST | `/run-tests/{analysis_id}` | Execute validation tests |
| GET | `/status/{analysis_id}` | Retrieve analysis status |
| POST | `/finish/{analysis_id}` | Finish analysis session |

## 🧠 RAG Knowledge Base

CodeGuard AI uses historical CI/CD failure information to improve the relevance of generated fixes.

The LogChunks dataset was processed to extract **797 annotations from 80 XML files**, with no parsing errors in the extraction run.

The extracted information supports similarity-based retrieval of historical failure examples.

The RAG component uses:
- Sentence Transformers for text embeddings.
- ChromaDB for vector storage.
- Similarity search for retrieving relevant failure examples.

## 🔐 Privacy and Security

CodeGuard AI follows a local-first design.

In the local configuration:
- Project files can be processed locally.
- The LLM runs through Ollama.
- Docker provides an isolated environment for test execution.
- Approved fixes are applied to a separate working copy.
- The original uploaded project is kept separate from the repair workspace.

**Important:** Local privacy characteristics should not be assumed for the public cloud demo. Cloud deployment involves processing through hosted infrastructure and should be configured with appropriate security and data-retention controls.

## ☁️ Deployment

The application has separate frontend and backend services:

- **Frontend:** Streamlit web application.
- **Backend:** FastAPI application.
- **Hosting:** Render.

The frontend communicates with the backend using its deployed API URL.

The cloud configuration is intended as a lightweight demonstration. Full local functionality depends on the availability of Ollama, RAG dependencies, and Docker execution.

## 🎯 Project Objectives

- Reduce manual effort in debugging CI/CD failures.
- Automate code failure analysis and patch generation.
- Integrate LLMs with historical debugging knowledge.
- Introduce human approval into AI-generated code repair.
- Validate fixes through automated testing.
- Explore iterative AI-driven software debugging.

## 🔮 Future Enhancements

- Support for additional programming languages.
- Integration with GitHub Actions and other CI/CD platforms.
- Improved patch validation and rollback mechanisms.
- Enhanced retrieval using larger failure datasets.
- Support for scalable cloud-based model inference.
- Detailed repair analytics and reporting.

## 👩‍💻 Author

**Spoorthi Bandi**

B.Tech – Computer Science and Engineering

GitHub: [Spoorthi-Bandi](https://github.com/Spoorthi-Bandi)

---

*CodeGuard AI – Making CI/CD debugging smarter with AI.*
