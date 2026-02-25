# AG2 Async Workflow Server

Private multi-agent system using [AG2/AutoGen](https://github.com/microsoft/autogen) with a generic FastAPI async bridge. Uses **Zhipu AI's GLM-4.7** via [z.ai](https://z.ai) (OpenAI-compatible API).

## Architecture

```
Client  -->  FastAPI bridge (:8000)  -->  AutoGen Studio (:8081)
                  |                              |
            POST /workflow/run           Runs AG2 workflows
            GET  /workflow/status/:id    (debate, summarize, etc.)
```

- **api-bridge** — Thin async FastAPI server that accepts workflow requests, returns ticket IDs, and polls AutoGen Studio for results.
- **autogen-studio** — AutoGen Studio UI + API for designing and running multi-agent workflows.

## z.ai / GLM-4.7 Setup

1. Get an API key from [z.ai](https://z.ai).
2. In AutoGen Studio UI (`http://localhost:8081`), create a model with:
   - **Model name**: `glm-4.7`
   - **API type**: OpenAI-compatible
   - **Base URL**: `https://api.z.ai/api/coding/paas/v4`
   - **API key**: your z.ai key

## Local Development

```bash
# Clone
git clone https://github.com/<username>/ag2-test.git
cd ag2-test

# Configure
cp .env.example .env
# Edit .env with your ZAI_API_KEY

# Run
docker compose up -d --build

# Verify
curl http://localhost:8000/health
```

## Server Deployment (Ubuntu)

```bash
# One-time setup
git clone https://github.com/<username>/ag2-test.git
cd ag2-test
cp .env.example .env   # edit with your ZAI_API_KEY
docker compose up -d --build

# Update after new commits
git pull
docker compose up -d --build

# Or pull pre-built api-bridge from ghcr.io:
# docker compose pull && docker compose up -d
```

## API Usage

### Submit a workflow run

```bash
curl -X POST http://localhost:8000/workflow/run \
  -H "Content-Type: application/json" \
  -d '{"workflow_id": "my-workflow", "message": "hello"}'
```

Response:
```json
{"ticket_id": "a1b2c3d4..."}
```

### Check status

```bash
curl http://localhost:8000/workflow/status/<ticket_id>
```

Response:
```json
{
  "ticket_id": "a1b2c3d4...",
  "status": "completed",
  "result": "...",
  "error": null
}
```

### Health check

```bash
curl http://localhost:8000/health
```

## CI/CD

On every push to `main`, a GitHub Action builds the `api-bridge` Docker image and pushes it to `ghcr.io`. No extra secrets needed — it uses the automatic `GITHUB_TOKEN`.
