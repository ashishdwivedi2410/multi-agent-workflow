# Multi-Agent Customer Support Resolver

A multi-agent workflow built with **LangGraph** and the **Anthropic API**
that autonomously resolves customer support tickets end-to-end: it
classifies the ticket, retrieves relevant policy context (RAG), takes real
action via tool-calling (refunds, password resets, order lookups), has a QA
agent review the response, and loops back for revision — or escalates to a
human — if the response doesn't pass review.

This isn't a single chatbot wrapper. It's four specialized agents handing
off state to one another through an explicit, inspectable graph.

## Architecture

```
 ticket ──▶ Triage Agent ──▶ Research Agent ──▶ Action Agent ──▶ Reviewer Agent
            (classify)        (RAG lookup)      (tool-calling)    (QA check)
                                                       ▲                │
                                                       │                │
                                          revise (if rejected,          │
                                           revisions remain)  ◀─────────┘
                                                       │
                                        max revisions reached
                                                       │
                                                       ▼
                                              Escalate to human
```

| Agent | Responsibility |
|---|---|
| **Triage** | Classifies the ticket's category (`refund`, `password_reset`, `shipping`, `general`) and urgency |
| **Research** | Retrieves relevant company-policy snippets (simple keyword-search "RAG"; swap in a real vector DB to upgrade) |
| **Action** | Uses real Anthropic tool-use to call backend functions (`process_refund`, `reset_password`, `lookup_order_status`), then drafts a customer-facing response |
| **Reviewer (QA)** | Reviews the draft for accuracy, tone, and policy compliance; approves it or sends it back to Action with feedback |
| **Orchestrator** (LangGraph) | Owns control flow: routes between agents, caps revision loops at `MAX_REVISIONS`, and escalates to a human if QA never approves |

Every step is appended to a `trace` in the shared state, so a full run
prints a readable log of exactly which agent did what and why.

## Setup

```bash
git clone <this-repo>
cd multi-agent-workflow
pip install -r requirements.txt
cp .env.example .env
# edit .env and add your ANTHROPIC_API_KEY
```

## Usage

```bash
python main.py "I want a refund for order ORD-1001, it arrived broken."
python main.py --email alice@example.com "I forgot my password, can you reset it?"
python main.py "What's the status of my order ORD-1002?"
```

Example output:

```
============================================================
AGENT TRACE
============================================================
  [Triage] category='refund' urgency='medium'
  [Research] found 2 relevant knowledge-base snippet(s)
  [Action] drafted response (attempt 1), 1 tool call(s) requested
  [Reviewer] approved=True

============================================================
TOOLS INVOKED
============================================================
  process_refund({'order_id': 'ORD-1001', 'reason': 'arrived broken'}) -> {"success": true, ...}

============================================================
FINAL RESPONSE TO CUSTOMER
============================================================
Hi! I'm sorry to hear your order arrived broken. I've processed a full
refund of $49.99 to your original payment method — you should see it
within 5-7 business days. Let us know if there's anything else we can help with!
```

## Project structure

```
multi-agent-workflow/
├── .github/workflows/
│   ├── ci.yml            # runs tests on every push/PR
│   └── deploy.yml         # builds image, pushes to ECR, deploys via SAM (main branch)
├── src/
│   ├── state.py            # shared TicketState passed between agents
│   ├── llm.py                # Anthropic API wrapper (text + tool-use); reads key from
│   │                           # env locally or AWS Secrets Manager when deployed
│   ├── tools.py               # mock backend functions + tool schemas
│   ├── knowledge_base.py       # keyword-search "RAG" for policy docs
│   ├── graph.py                # LangGraph StateGraph: wiring, routing, revision loop
│   ├── service.py               # shared resolve_ticket() used by CLI and API
│   ├── api.py                    # FastAPI app + Lambda handler (via Mangum)
│   └── agents/
│       ├── triage.py
│       ├── researcher.py
│       ├── action.py
│       └── reviewer.py
├── tests/
│   └── test_graph.py
├── main.py                # CLI entrypoint
├── Dockerfile               # Lambda container image
├── template.yaml             # AWS SAM template (Lambda + API Gateway + Secrets Manager)
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
└── LICENSE
```

## Running the API locally

```bash
uvicorn src.api:app --reload
# then:
curl -X POST http://localhost:8000/resolve \
  -H "Content-Type: application/json" \
  -d '{"ticket_text": "I want a refund for order ORD-1001, it arrived broken."}'
```

Interactive docs at `http://localhost:8000/docs`.

## CI/CD

**`.github/workflows/ci.yml`** — on every push and PR: installs dependencies,
compile-checks all source files, runs the offline test suite across Python
3.11 and 3.12.

**`.github/workflows/deploy.yml`** — on push to `main` (after CI passes):
builds the Lambda container image, pushes it to Amazon ECR, and deploys the
stack via `sam deploy`. Uses GitHub's OIDC provider to assume an AWS IAM role
— no long-lived AWS access keys stored in GitHub.

Required repo secrets for deployment:

| Secret | Purpose |
|---|---|
| `AWS_ROLE_TO_ASSUME` | IAM role ARN configured to trust GitHub's OIDC provider |
| `AWS_REGION` | e.g. `us-east-1` |
| `ECR_REPOSITORY` | ECR repo name to push the Lambda image to |
| `ANTHROPIC_API_KEY` | passed to SAM, stored in AWS Secrets Manager by the stack (never sits in Lambda env vars as plaintext) |

## Deploying to AWS manually

The same stack can be deployed from your machine without GitHub Actions:

```bash
# 1. Build the container image and push it to ECR
aws ecr create-repository --repository-name multi-agent-ticket-resolver
aws ecr get-login-password | docker login --username AWS --password-stdin <account-id>.dkr.ecr.<region>.amazonaws.com

sam build
sam deploy --guided \
  --image-repository <account-id>.dkr.ecr.<region>.amazonaws.com/multi-agent-ticket-resolver \
  --parameter-overrides AnthropicApiKey=<your-key>
```

`sam deploy --guided` walks you through stack name, region, and confirms
changes before creating: an ECR-backed Lambda function (`src.api.handler`),
an API Gateway REST API with `/health` and `/resolve` routes, and a Secrets
Manager secret holding the Anthropic key (referenced by the function, never
stored as a plaintext environment variable).

Tear it down with:

```bash
sam delete --stack-name multi-agent-ticket-resolver
```

## Testing

```bash
pip install pytest
pytest tests/ -v
```

The included tests cover the knowledge base, mock tool execution, and graph
structure without requiring an API key. End-to-end agent behavior (actual
LLM outputs) should be verified by running `main.py` with a real key.

## Design notes / things to call out in an interview

- **Real tool-calling, not simulated:** the Action agent uses Anthropic's
  native tool-use API. The model decides *whether* and *which* tool to
  call; the code executes it and feeds the result back for a final
  natural-language response.
- **Explicit control flow, not implicit chaining:** LangGraph's
  `add_conditional_edges` makes the revision/escalation logic a first-class,
  inspectable part of the graph rather than buried in a prompt.
- **Bounded retries:** `MAX_REVISIONS` prevents infinite agent loops — a
  common failure mode in naive multi-agent systems.
- **Observability:** the `trace` list gives a full audit trail per ticket,
  which matters a lot in real support/ops systems.

## Extending this project (good "future work" talking points)

- Swap `knowledge_base.py`'s keyword search for a real vector store
  (Chroma/Pinecone) + embeddings for true semantic RAG.
- Add a second reviewer pass focused specifically on tone/brand voice.
- Persist `trace` + tool calls to a database for analytics (resolution
  rate, revision rate, most common escalation reasons).
- Wrap `main.py` in a FastAPI endpoint and add a small dashboard showing
  live agent traces per ticket.

## Suggested resume bullet

> Built a multi-agent customer support automation system (LangGraph +
> Anthropic API) with specialized triage, RAG-based research, tool-calling
> action, and QA reviewer agents; implemented bounded revision loops and
> automatic escalation to humans, with full execution tracing across the
> agent graph.