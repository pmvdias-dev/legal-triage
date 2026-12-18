# Legal Contract Triage

A web app that reads a contract or other legal document (and optionally a photo of a signed page), extracts structured facts, checks them against the company's contract playbook, and recommends one of three outcomes: **approve**, **review** or **escalate**. Every finding cites the playbook document it came from or quotes the contract text it relies on. When the system cannot find support, it says so and sends the document to a human review queue instead of guessing.

It is decision support for a legal or procurement team. It is not legal advice.

![Architecture](docs/architecture.png)

The lower part of the diagram is the agent flow. A plain version generated from the code is in `docs/agent-graph.png`.

## What it does

1. **Upload** a PDF, Word or text file, plus an optional JPG or PNG (for example a signature page).
2. **Extract** the document type, parties, dates, amounts, clauses and risk flags as validated JSON.
3. **Run an agent** that picks tools (routing metadata, list of missing fields, signature-image analysis), writes a search query, retrieves playbook passages, and keeps only the useful ones.
4. **Draft findings** with citations, then **check them**: every quote must appear in the contract, and a second model call judges whether each claim is supported by the cited playbook text. Up to two redrafts, then escalate.
5. **Decide** with fixed rules in code (`backend/app/rules.py`), not with the model. Sensitivity, confidence and risk terms set the outcome.
6. **Show** live progress, the result with sources and gaps ("not covered by the playbook"), and a review queue where a person records a decision.

## Guideline requirements

| Requirement | Where |
| --- | --- |
| R1 Own frontend connected to a backend API | `frontend/` (React and Vite) calls the FastAPI endpoints in `backend/app/main.py` |
| R2 Structured extraction | `extract` node, schema in `backend/app/schemas.py` |
| R3 Agent that selects and calls tools | `agent_tools` node and `backend/app/tools.py` (three whitelisted tools, six steps at most) |
| R4 Image analysis | `backend/app/vision.py` (signed, unsigned or unreadable page) |
| R5 RAG with identified sources | `backend/app/kb.py` (Titan embeddings and FAISS), sources shown in the result |
| R6 Missing information and uncertainty visible | `not_covered`, `missing_fields` and confidence in the result |
| R7 Input and output validation, failure handling | `backend/app/validation.py`, Pydantic schemas, retries and escalation |
| R8 Tests for normal and edge cases | `backend/tests/` (61 tests) and `eval/` (13 cases) |
| R9 Prompt changes and their effect | `eval/prompt_log.md` |
| R10 AWS hosting | `infra/ec2.yaml`, `Dockerfile` |
| R11 AWS storage | `infra/s3-bucket.yaml` (uploads, playbook, results) |
| R12 IAM role, restricted network, secrets, logs | `infra/iam-role.yaml`, the security group in `infra/ec2.yaml`, `docs/security-model.md` |
| R13 Cost estimate and cleanup | `docs/cost.md`, `docs/cleanup.md` |
| R14 Technology choices | table below |
| R15 Code and setup instructions | this file |
| R16 Architecture diagram | `docs/architecture.png` |
| R17 Evaluation, prompt improvements, limitations | `eval/`, `eval/prompt_log.md`, `docs/limitations.md` |
| R18 Demo with a success and a failure or review case | recorded from the deployed URL |

## Technology choices

| Choice | Used | Why |
| --- | --- | --- |
| Model | Claude Haiku 4.5 on Amazon Bedrock (Converse API) | One API for text, images and tool use, and it authenticates with the instance role, so no API key is stored. Cheap enough for about eight calls per document. |
| Embeddings | Amazon Titan Text Embeddings v2 | Same role-based access. The same model builds the index and embeds queries. |
| Vector search | FAISS `IndexFlatIP` in memory | Eight short playbook files do not need a managed vector database. The index rebuilds at startup. This is a known limit. |
| Orchestration | LangGraph | The flow has two loops and conditional branches. Loop limits are counters checked in Python, so the model cannot extend them. |
| Backend | FastAPI with server-sent events | Streams node-by-node progress to the page. |
| Frontend | React with Vite | The app has several views (submit, live run, result, queue) that share state, and it is easier to extend than hand-written scripts. |
| Database | SQLite on a Docker volume | Simple and enough for one instance. This limits the app to a single instance. |
| Object storage | S3, private, versioned, encrypted | Uploads, playbook source files and result JSON. |
| Hosting | EC2 and Docker | Cheap and straightforward for a demo. |
| Infrastructure as code | CloudFormation | The AWS pieces are reproducible and can be deleted as stacks. |
| Observability | CloudWatch Logs, one alarm, one budget | Structured JSON logs carry the job id. |

## Run locally

Requirements: Python 3.12 or newer, Node 20 or newer, AWS credentials with access to Bedrock in `us-east-1`, and the two models enabled in your account.

```powershell
cd backend
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item ..\.env.example ..\.env     # then fill in the values
.venv\Scripts\python.exe -m pytest -q
```

Fill in `.env` with `AWS_REGION`, `BEDROCK_MODEL_ID` (an inference profile id such as the `us.` Claude Haiku 4.5 one), `EMBED_MODEL_ID`, and optionally `S3_BUCKET`. Leave `S3_BUCKET` empty to keep everything local. If you use a named AWS profile, add `AWS_PROFILE`. Never put access keys in this file.

The pytest run skips one live test. Set `RUN_AWS=1` to include it (it calls Bedrock).

Build the frontend, then start the API, which serves the built page:

```powershell
cd ..\frontend
npm ci
npm run build
cd ..\backend
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Open `http://localhost:8000`. For frontend development, run `npm run dev` in `frontend/`; it proxies `/api` to port 8000.

To run one document without the web page: `.venv\Scripts\python.exe run_local.py ..\eval\docs\01_mutual_nda.pdf`.

## Run with Docker

```powershell
$env:HOST_PORT = "8000"
docker compose -f docker-compose.yml -f docker-compose.local.yml up --build
```

The local override mounts your `~/.aws` folder read-only into the container. Nothing is baked into the image. The compose files read `BEDROCK_MODEL_ID` and `S3_BUCKET` from your environment or `.env`.

## Deploy to AWS

All steps use the AWS CLI with a profile that has the permissions in `infra/deployer-policy.json`. Run them from the repository root, in this order. The values in angle brackets are yours.

```powershell
$env:AWS_REGION = "us-east-1"
aws cloudformation deploy --stack-name legal-triage-s3  --template-file infra/s3-bucket.yaml
aws cloudformation deploy --stack-name legal-triage-iam --template-file infra/iam-role.yaml --capabilities CAPABILITY_NAMED_IAM
aws cloudformation deploy --stack-name legal-triage-ecr --template-file infra/ecr-repo.yaml
```

Build and push the image (the instance is x86, so build for `linux/amd64`):

```powershell
$ACCOUNT = aws sts get-caller-identity --query Account --output text
$REG = "$ACCOUNT.dkr.ecr.us-east-1.amazonaws.com"
aws ecr get-login-password | docker login --username AWS --password-stdin $REG
docker build --platform linux/amd64 -t "$REG/legal-triage:latest" .
docker push "$REG/legal-triage:latest"
```

Create the instance. Use your own public address with `/32` so only you can reach it:

```powershell
$IP = (Invoke-RestMethod https://checkip.amazonaws.com).Trim()
aws cloudformation deploy --stack-name legal-triage-ec2 --template-file infra/ec2.yaml --parameter-overrides "AllowedCidr=$IP/32"
aws cloudformation deploy --stack-name legal-triage-monitoring --template-file infra/monitoring.yaml --parameter-overrides "AlertEmail=<your-email>"
```

The instance start-up script installs Docker, pulls the image and runs it with the role credentials and CloudWatch logging. The stack output `Url` is the address to open. SNS sends a confirmation email to the alert address, and the alarm sends nothing until that link is clicked. After the first start, set log retention once: `aws logs put-retention-policy --log-group-name /legal-triage/app --retention-in-days 14`.

To tear everything down, follow `docs/cleanup.md`.

## Security model

The deployed system uses one allowed IP address, plain HTTP and no login, which is acceptable only for a restricted demo with non-sensitive documents. What is protected and what is not is written out in [docs/security-model.md](docs/security-model.md).

## Evaluation

The evaluation set is 13 cases in `eval/cases.json` over documents in `eval/docs/` and photos in `eval/images/`, including an off-topic document, a prompt-injection attempt, a document the playbook does not cover, and three signature-page photos. Run it from `backend/` with `.venv\Scripts\python.exe ..\eval\run_eval.py`. It prints per-case checks and a summary, and saves a JSON file under `eval/results/`.

| Measure | First run | After the changes |
| --- | --- | --- |
| Correct outcome | 77% (10 of 13) | 92% (12 of 13) |
| Playbook document found | 85% (11 of 13) | 92% (12 of 13) |
| Answer supported by its sources (model judge) | 80% of 5 judged | 100% of 11 judged |
| Cases needing a repeated model call because of invalid JSON | 1 | 0 |

An average document takes about 38 seconds and 7.4 model calls. Every prompt and rule change, with the failing case it targeted and its measured effect, is in [eval/prompt_log.md](eval/prompt_log.md). It includes one change that I reverted because a repeated comparison showed no effect. Each result is a single run unless the log says otherwise, and with 13 cases one case is about 8 points, so treat the numbers as direction, not accuracy. Two cases still fail in every run (a document the playbook does not cover comes out as `review` instead of `escalate`, and the clean NDA does not cite its playbook file).

## Cost and cleanup

[docs/cost.md](docs/cost.md) has the measured cost per document (about 1.6 cents at list prices) and the monthly infrastructure estimate. [docs/cleanup.md](docs/cleanup.md) lists the steps to remove everything.

## Known limitations

See [docs/limitations.md](docs/limitations.md). The main ones: a small answer key, run-to-run variation, keyword-based risk rules, a single instance with SQLite, no login, no scanned-PDF OCR, and an eight-file playbook.

## Repository map

| Path | Content |
| --- | --- |
| `backend/app/` | API, agent graph, rules, validation, retrieval, storage |
| `backend/tests/` | 61 unit and integration tests with a scripted model |
| `frontend/` | React application |
| `kb/` | The eight playbook files, with deliberate gaps (export controls, IP assignment, non-compete) |
| `eval/` | Cases, documents, images, runner, saved results, prompt log |
| `infra/` | CloudFormation templates and the deployer policy |
| `docs/` | Architecture diagram, security model, cost, cleanup, limitations |
| `Dockerfile`, `docker-compose*.yml` | Container build and local run |
