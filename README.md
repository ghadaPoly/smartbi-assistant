# SmartBI Assistant

![Python](https://img.shields.io/badge/python-3.11-blue)
![Docker](https://img.shields.io/badge/docker-ready-2496ED)
![CI/CD](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF)
![Azure](https://img.shields.io/badge/deployed%20on-Azure%20Container%20Apps-0078D4)

**Ask questions about your sales data in plain language, and get a SQL query, a table, a chart and a written insight back. No SQL knowledge required.**

SmartBI Assistant is a containerized LLM application powered by **Azure OpenAI**, built and deployed through a complete **Docker + GitHub Actions CI/CD** pipeline to **Azure Container Apps**.

> **Live application:** https://smartbi-frontend-app.mangowater-dbf903c2.westeurope.azurecontainerapps.io/
>
> **API documentation (Swagger):** https://smartbi-backend-app.mangowater-dbf903c2.westeurope.azurecontainerapps.io/docs
>
> **Demo:** screen recordings of the running application and of its Azure deployment are in the [`demo/`](demo/) folder.
>
> The first request after a period of inactivity can take 10–30 seconds (see [Notes and limitations](#notes-and-limitations)).

---

## Table of contents

1. [The problem](#the-problem)
2. [How it works](#how-it-works)
3. [Tech stack](#tech-stack)
4. [Project structure](#project-structure)
5. [Run it locally](#run-it-locally)
6. [Deploy to Azure](#deploy-to-azure)
7. [CI/CD pipeline](#cicd-pipeline)
8. [Security](#security)
9. [Design decisions](#design-decisions)
10. [Notes and limitations](#notes-and-limitations)
11. [Project requirements checklist](#project-requirements-checklist)

---

## The problem

Business data is usually locked behind SQL and BI dashboards. A sales manager who wants to know *"Which region sold the most last quarter?"* has to wait for an analyst, or learn SQL.

SmartBI Assistant removes that barrier: the user types a question in natural language (French or English), and the application finds the answer in the database and explains it.

**Example questions** (on the included sample sales dataset):

- *Which product sold the most?*
- *What is the revenue by region?*
- *How do sales evolve month by month?*
- *Compare the three product categories.*

---

## How it works

The LLM is called **twice per question, with two different roles**, and it **never touches the database directly**.

```mermaid
flowchart LR
    U[User] --> F[Streamlit frontend]
    F -->|POST /ask| B[FastAPI backend]
    B -->|1. question + schema + tool definition| L1[Azure OpenAI<br/>function calling]
    L1 -->|SQL query as tool arguments| B
    B -->|2. validate| V{SELECT only?}
    V -->|yes| D[(SQLite<br/>read-only)]
    V -->|no| X[400 error]
    D -->|DataFrame| B
    B -->|3. question + result| L2[Azure OpenAI<br/>explanation]
    L2 -->|insight| B
    B -->|SQL + data + insight + chart| F
```

1. **LLM call #1: the decision-maker.** Using *function calling*, the model receives the question and the table schema and returns the arguments of a `query_sales_db` function, i.e. a SQL query. The output is structured, not free text.
2. **Validation and execution.** The backend validates the query (see [Security](#security)) and runs it against a read-only SQLite database.
3. **Automatic chart.** Pandas and Plotly pick a line chart for time series and a bar chart otherwise.
4. **LLM call #2: the communicator.** The model receives the question and the result rows and writes a short insight, instructed to use only the figures present in the result.

### API

| Method | Route | Description |
|---|---|---|
| `POST` | `/ask` | Takes `{"question": "..."}`, returns `sql_generated`, `data`, `explanation`, `chart` |
| `GET` | `/health` | Health check, used by the CI/CD smoke test |
| `GET` | `/docs` | Interactive Swagger UI (deployed: link at the top of this file; locally: http://localhost:8000/docs) |

Example exchange:

```json
// POST /ask
{ "question": "Which product sold the most?" }

// Response (abridged)
{
  "sql_generated": "SELECT product_name, SUM(quantity) ...",
  "data": [{ "product_name": "Jeans", "total_qty": 1066 }],
  "explanation": "Jeans is the best-selling product with 1,066 units sold...",
  "chart": "{ ...Plotly JSON... }"
}
```

---

## Tech stack

| Layer | Technology |
|---|---|
| LLM | Azure OpenAI (`gpt-5-mini`, Global Standard deployment named `smartbi-llm`) |
| Backend | Python 3.11, FastAPI, Uvicorn, Pydantic |
| Data | SQLite (500 generated sales rows), Pandas |
| Charts | Plotly |
| Frontend | Streamlit |
| Containers | Docker, Docker Compose |
| Image registry | GitHub Container Registry (GHCR) |
| CI/CD | GitHub Actions |
| Hosting | Azure Container Apps |
| Quality | pytest, ruff |

---

## Project structure

```
smartbi-assistant/
├── .github/workflows/ci-cd.yml   # CI/CD pipeline
├── backend/
│   ├── main.py                   # FastAPI app (/ask, /health)
│   ├── llm_service.py            # the two Azure OpenAI calls
│   ├── functions_schema.py       # tool definition + table schema for the LLM
│   ├── db_service.py             # SQL validation + read-only execution
│   ├── chart_service.py          # automatic chart selection
│   ├── tests/                    # pytest unit tests
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── streamlit_app.py          # user interface
│   ├── requirements.txt
│   └── Dockerfile
├── data/
│   ├── seed_data.py              # generates the sample database
│   └── sample_sales.db
├── demo/                         # demo videos
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Run it locally

### Prerequisites

- Python 3.11 and Git
- Docker Desktop (for the container workflow)
- An Azure OpenAI resource with a deployed chat model (see [Deploy to Azure](#1-azure-openai))

### 1. Get the code and configure it

Clone this repository (green **Code** button on GitHub), then:

```bash
cd smartbi-assistant
cp .env.example .env        # Windows cmd: copy .env.example .env
```

Edit `.env`:

| Variable | Description | Example |
|---|---|---|
| `AZURE_OPENAI_KEY` | Key of your Azure OpenAI resource (`az cognitiveservices account keys list`) | *(secret, never commit it)* |
| `AZURE_OPENAI_ENDPOINT` | Endpoint, **with trailing slash** | `https://smartbi-openai.openai.azure.com/` |
| `AZURE_OPENAI_DEPLOYMENT` | Name of the model **deployment** (not the model name) | `smartbi-llm` |

> `.env` is git-ignored and excluded from Docker images. Never commit it.

### 2a. With Docker (recommended)

```bash
docker compose up --build
```

- Frontend: http://localhost:8501
- Backend / Swagger: http://localhost:8000/docs

Stop with `Ctrl+C`, then `docker compose down`.

### 2b. Without Docker

Two terminals are needed. First create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows cmd   (Linux/macOS: source .venv/bin/activate)
pip install -r backend/requirements.txt -r frontend/requirements.txt
```

**Terminal 1, backend:**

```bash
cd backend
uvicorn main:app --reload
```

**Terminal 2, frontend** (activate the virtual environment again in this terminal):

```bash
cd frontend
streamlit run streamlit_app.py
```

To regenerate the sample database (from the repository root): `python data/seed_data.py`.

### 3. Run the tests

```bash
cd backend
python -m pytest tests -v
```

---

## Deploy to Azure

The application runs on **Azure Container Apps**; images are stored in **GHCR**. The commands below use Bash (Git Bash or WSL) and the Azure CLI. They reuse the real resource names of this project and read every other value from your Azure and Git configuration, so they can be pasted as they are after `az login`.

```bash
RG=smartbi-rg-ghada
OPENAI=smartbi-openai
ENVIRONMENT=smartbi-env
OWNER=$(git remote get-url origin | sed -E 's#.*github.com[:/]([^/]+)/.*#\1#' | tr 'A-Z' 'a-z')
```

### 1. Azure OpenAI

```bash
az provider register --namespace Microsoft.CognitiveServices

az cognitiveservices account create --name $OPENAI --resource-group $RG \
  --kind OpenAI --sku S0 --location westeurope --custom-domain $OPENAI --yes

az cognitiveservices account deployment create --name $OPENAI --resource-group $RG \
  --deployment-name smartbi-llm --model-name gpt-5-mini --model-version "2025-08-07" \
  --model-format OpenAI --sku-name GlobalStandard --sku-capacity 10
```

Model availability and quotas depend on the subscription and region. List what is available with `az cognitiveservices account list-models --name $OPENAI --resource-group $RG`.

### 2. Container Apps environment

```bash
az provider register --namespace Microsoft.App
az provider register --namespace Microsoft.OperationalInsights
az containerapp env create --name $ENVIRONMENT --resource-group $RG --location westeurope
```

### 3. First image push to GHCR

Create a GitHub personal access token with the `write:packages` scope and export it as the `GH_PAT` environment variable, then:

```bash
echo "$GH_PAT" | docker login ghcr.io -u "$OWNER" --password-stdin
docker build -f backend/Dockerfile  -t ghcr.io/$OWNER/smartbi-backend:latest .
docker build -f frontend/Dockerfile -t ghcr.io/$OWNER/smartbi-frontend:latest .
docker push ghcr.io/$OWNER/smartbi-backend:latest
docker push ghcr.io/$OWNER/smartbi-frontend:latest
```

Set both packages to **Public** (GitHub profile → Packages → Package settings → Change visibility) so Azure can pull them without credentials. The images contain no secrets. This push is only needed once: afterwards the pipeline builds and pushes the images.

### 4. Create the two Container Apps

```bash
KEY=$(az cognitiveservices account keys list --name $OPENAI --resource-group $RG --query key1 -o tsv)
ENDPOINT=$(az cognitiveservices account show --name $OPENAI --resource-group $RG --query properties.endpoint -o tsv)

az containerapp create --name smartbi-backend-app --resource-group $RG \
  --environment $ENVIRONMENT --image ghcr.io/$OWNER/smartbi-backend:latest \
  --target-port 8000 --ingress external --min-replicas 0 --max-replicas 1 \
  --secrets azure-openai-key=$KEY \
  --env-vars AZURE_OPENAI_KEY=secretref:azure-openai-key \
             AZURE_OPENAI_ENDPOINT=$ENDPOINT AZURE_OPENAI_DEPLOYMENT=smartbi-llm

BACKEND_FQDN=$(az containerapp show --name smartbi-backend-app --resource-group $RG \
  --query properties.configuration.ingress.fqdn -o tsv)

az containerapp create --name smartbi-frontend-app --resource-group $RG \
  --environment $ENVIRONMENT --image ghcr.io/$OWNER/smartbi-frontend:latest \
  --target-port 8501 --ingress external --min-replicas 0 --max-replicas 1 \
  --env-vars BACKEND_URL=https://$BACKEND_FQDN

az containerapp show --name smartbi-frontend-app --resource-group $RG \
  --query properties.configuration.ingress.fqdn -o tsv
```

The last command prints the public address of the application. The Azure OpenAI key is stored as a Container Apps **secret**, never in the image or the repository.

### 5. Connect GitHub Actions to Azure

```bash
az ad sp create-for-rbac --name "smartbi-cicd" --role contributor \
  --scopes /subscriptions/$(az account show --query id -o tsv)/resourceGroups/$RG --sdk-auth
```

Store the JSON output as the repository secret **`AZURE_CREDENTIALS`** (Settings → Secrets and variables → Actions). It is the only secret the pipeline needs.

---

## CI/CD pipeline

Defined in [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml). Runs are listed in the **Actions** tab of the repository.

```mermaid
flowchart LR
    P[git push to main] --> T[test<br/>ruff + pytest]
    T --> B[build-and-push<br/>images to GHCR]
    B --> D[deploy<br/>az containerapp update]
    D --> S[smoke test<br/>GET /health]
```

| Job | Trigger | What it does |
|---|---|---|
| `test` | push and pull request | Installs dependencies, lints with **ruff**, runs **pytest** |
| `build-and-push` | push to `main`, after `test` | Builds the backend and frontend images, tags them with the **commit SHA** and `latest`, pushes them to **GHCR** using the built-in `GITHUB_TOKEN` |
| `deploy` | after `build-and-push` | Logs in to Azure, updates both Container Apps to the new SHA-tagged image, then **smoke-tests** `/health` with retries |

**Pipeline properties**

- **Tests gate deployment:** if lint or tests fail, nothing is built or deployed.
- **Traceable releases:** every deployment runs an image tagged with its commit SHA, which makes rollbacks straightforward.
- **Pull requests only run tests**, they never deploy.
- **Verified deployments:** the smoke test fails the pipeline if the new version does not answer.
- **No secrets in code:** the pipeline uses `GITHUB_TOKEN` for GHCR and one Azure credential secret.

---

## Security

LLM-generated SQL is treated as **untrusted input**, with two independent layers of defense:

1. **Application-level validation** (`db_service.is_safe_query`): the query must be a single statement that starts with `SELECT`, and statements containing `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, `CREATE`, `ATTACH`, `DETACH` or `PRAGMA` are rejected.
2. **Read-only database connection:** SQLite is opened with `mode=ro`, so even a query that slipped through could not modify data.

Other measures:

- Structured output through **function calling** instead of parsing free text.
- The explanation prompt forbids inventing figures not present in the result.
- Secrets live in **Container Apps secrets** and a git-ignored `.env`; `.dockerignore` keeps `.env` out of images.
- Only the first 50 result rows are sent to the model for the explanation.

---

## Design decisions

| Decision | Reason |
|---|---|
| **Two LLM calls with distinct roles** | Separates *deciding what to query* (structured) from *explaining the result* (natural language). The model never has direct database access. |
| **GitHub Container Registry instead of Azure Container Registry** | Free, integrated with the repository, authenticated by `GITHUB_TOKEN` (no extra secret). Switching to ACR would only require changing the image prefix and the login step of the workflow. |
| **SQLite** | Lightweight, zero-config, trivial to containerize. Ideal for a prototype with a bundled dataset. |
| **Streamlit frontend** | Fast to build, handles tables and Plotly charts natively. |
| **Scale to zero (`--min-replicas 0`)** | Keeps hosting costs at zero when idle. Trade-off: a cold start on the first request. |
| **Separate frontend and backend containers** | Independent scaling and deployment, and a reusable REST API with its own Swagger documentation. |

---

## Notes and limitations

- **Cold start:** with scale-to-zero, the first request after a period of inactivity can take 10–30 seconds. Open the app a minute before using it.
- **Rate limit:** the model deployment is limited to 10 requests per minute; each question uses 2 calls, so about 5 questions per minute.
- **Single table:** the schema description given to the model covers one `sales` table with synthetic data.
- **Public images:** the GHCR images are public (they contain no secrets). A more locked-down setup would use private images with a managed identity.
- **No authentication:** the API and UI are open, which is acceptable for a demo but not for production.

**Possible improvements:** user authentication, a PostgreSQL backend, multi-table schemas, query history, conversation memory, internal-only ingress for the backend, and infrastructure as code (Bicep or Terraform).

---

## Project requirements checklist

| Requirement | Where to find it |
|---|---|
| Application running an LLM via OpenAI / another provider from the Azure portal | Azure OpenAI deployment `smartbi-llm` (model `gpt-5-mini`), called in `backend/llm_service.py` |
| Dockerization | `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml` |
| CI/CD through GitHub | `.github/workflows/ci-cd.yml` |
| Deployment in the Azure portal | Azure Container Apps (see [Deploy to Azure](#deploy-to-azure)) |
| 1. Solves a simple but real problem | [The problem](#the-problem) |
| 2. DevOps best practices (containers + CI/CD) | [CI/CD pipeline](#cicd-pipeline) |
| 3. Prototype with demo video | Live application (link at the top of this file) and demo videos in [`demo/`](demo/) |
| 4. Private GitHub repository shared with the reviewer | Repository settings → Collaborators |
| 5. Well-documented repository | This README, `.env.example`, inline code docstrings |

---

## Author

**Ghada Ben Mansour**, CY Cergy Paris Université