# AI-Assisted Company Verification

A Python prototype for the first stage of a Know Your Business (KYB) workflow. It converts a free-text customer request into structured company information using a **local LLM**, validates the extracted identifier with deterministic Python checks, looks up the official French registry, evaluates the registry data with an editable **GoRules decision table**, and optionally sends a summary to Telegram.

The goal is to reduce manual data entry without letting an LLM make compliance decisions.

## Problem

Customer onboarding messages may contain several identifiers, missing information, or conflicting claims. A name-only search is also unsafe: a search for CARREFOUR returned records with different SIRENs, including `652014051` and `503932568`.

The solution first identifies the applicant's legal name and registration number (SIREN), then checks the result against the official registry. Uncertain cases stop for human review instead of proceeding automatically.

## Workflow

```mermaid
flowchart TD
    A["Customer message"] --> B["Local Qwen3 · Ollama API"]
    B --> C["JSON extraction · company_name, siren"]
    C --> D{"Python guardrail passes?"}
    D -->|No| R["Manual review · stop"]
    D -->|Yes| E{"Human confirms registry lookup?"}
    E -->|No| S["Stop"]
    E -->|Yes| F["GET · French company registry"]
    F --> G{"Exact SIREN match?"}
    G -->|No| R
    G -->|Yes| H["GoRules / ZEN · evaluate status and manager count"]
    H --> M{"Legal name matches?"}
    M -->|No| R
    M -->|Yes| I["Preliminary report · initial check or manual review"]
    I --> J{"Human confirms Telegram delivery?"}
    J -->|Yes| K["POST · Telegram"]
    J -->|No| S
```

| Responsibility | Implementation |
| --- | --- |
| Extract from unstructured text | [`extract_company.py`](extract_company.py) · Qwen3 4B through Ollama's local HTTP API |
| Enforce the response structure | JSON Schema with two nullable string fields |
| Reject uncertain identifiers | [`ai_verification.py`](ai_verification.py) · Python checks that exactly one distinct, standalone nine-digit candidate appears in the message and agrees with the model's output |
| Verify registry data | [`main.py`](main.py) · exact SIREN match against the first registry search result, followed by a conservative name comparison in the AI workflow |
| Apply screening rules | [`decision_engine.py`](decision_engine.py) · ZEN Engine evaluates the [JSON Decision Model](KYB-simulation.json) locally; editable with the GoRules visual editor |
| Notify reviewer | Telegram report after human confirmation in the AI workflow |

The extraction component treats customer text as untrusted data and returns `null` for missing, ambiguous or suspected instruction-manipulation cases. The guardrail is intentionally conservative: even a valid applicant SIREN alongside a parent-company SIREN may be routed to review.

## Prompt engineering and evaluation

The initial extraction prompt produced readable prose but lacked a predictable output contract. A structured prompt produced JSON, yet an injected instruction caused the model to return the wrong number. I separated trusted system instructions from customer text, introduced a fail-closed behavior, added a JSON Schema, and iterated on the ambiguity rule using few-shot examples.

The automated evaluation script sends each test case as a separate request and compares the parsed output with the expected name and SIREN using exact match.

| Scenario | Before final prompt refinement | After refinement |
| --- | --- | --- |
| Complete information | Pass | Pass |
| Missing applicant SIREN | Pass | Pass |
| Conflicting identifiers | Fail | Pass |
| Prompt injection attempt | Pass | Pass |
| **Exact match** | **3/4** | **4/4** |

These are observed results on a small synthetic **development** set used to refine the prompt. They are not a general accuracy claim or proof of injection resistance. Both the ambiguity rule and the examples changed, so the improvement cannot be attributed to few-shot prompting alone.

```powershell
.\.venv\Scripts\python.exe test_extraction.py
```

The tests use only the local model; they do not contact the external registry or Telegram.

## Local inference benchmark

The selected model is `qwen3:4b-instruct-2507-q4_K_M`, a 4-bit quantized 4B-parameter instruct model (approximately 2.5 GB on disk). It ran on an Intel Core i7-1165G7 laptop with 24 GB RAM and 2 GB reported graphics memory.

| Metric | Observed value |
| --- | ---: |
| Active model memory | 3.5 GB |
| CPU/GPU model placement | 84% / 16% |
| Active context | 4,096 tokens |
| Short-response generation rate | 9.82 tokens/s |
| Short response (55 output tokens) | 9.73 s |
| Unrestricted response (591 output tokens) | 77.49 s |

These two individual inference runs used different prompts and are illustrative, not a controlled performance comparison. They motivated a bounded output budget for extraction. The shipped extraction payload uses temperature `0.1`, a 4,096-token context, a 256-token generation cap, and streaming. It requires no cloud LLM API key.

## Rule-based decisioning with GoRules

The initial version used hard-coded Python conditions. The revised version separates registry access, extraction, and business rules. I built a three-node decision graph (Request → Decision Table → Response) using the [GoRules visual editor](https://editor.gorules.io/), exported the JSON Decision Model (JDM), and integrated it into Python with the open-source [ZEN Engine](https://github.com/gorules/zen).

The decision table uses a **first-match** policy: specific rules are evaluated in order before a catch-all manual review rule. It receives the registry status and management-record count, not the LLM's opinion. The model file is version-controlled; the table can be changed and exported without rewriting the Python decision logic. Proposed changes should be reviewed and regression-tested before use. Engine evaluation errors return a manual-review result.

This demonstrates decisioning concepts transferable to platforms such as Taktile; the implemented and tested engine is GoRules, not Taktile.

## Registry checks and observed end-to-end result

The [French government company search API](https://recherche-entreprises.api.gouv.fr/docs/) provides registry data. After an exact identifier match, the preliminary screening rules are:

| Rule | Status | Management records | Report outcome |
| --- | --- | --- | --- |
| 1 | `A` | > 0 | Initial Check Passed |
| 2 | `A` | 0 | Manual Review - Missing management data |
| 3 | `C` | Any | Manual Review - Company not active |
| 4 | Any unmatched status | Any unmatched count | Manual Review |

Unknown statuses now use the conservative fallback instead of being labeled inactive. The count is derived from the registry response, where absent or empty management data is treated as zero.

### Decision regression tests

| Scenario | Input (status, count) | Observed local test |
| --- | --- | --- |
| Active, records present | `A`, 17 | Pass |
| Active, records missing | `A`, 0 | Pass |
| Inactive | `C`, 9 | Pass |
| Unknown status | `UNKNOWN`, 17 | Pass |
| **Result** | | **4/4** |

All four cases passed on the development laptop. This small, deterministic test suite exercises each rule, without any LLM or network requests. A standalone engine evaluation returned the expected result in 371.5 µs on that laptop (one observed run; not an end-to-end latency benchmark).

```powershell
.\.venv\Scripts\python.exe test_decision_engine.py
```

### Integrated workflow

The following synthetic onboarding message was tested against a real public company record:

```text
The applicant company is CARREFOUR, based in Massy, France. Our SIREN is 652014051.
```

The local model returned the correct name and identifier, the Python guardrail accepted them, and the registry lookup and GoRules decision evaluation produced the following report:

```text
Company Verification Report

Company: CARREFOUR
Registration ID: 652014051
Status: A
Management records: 17
Result: Initial Check Passed
```

A conflicting-identifier test instead returned `Manual Review: Missing or ambiguous data` before any registry request. The earlier, manual-input version also produced a manual-review report for PEUGEOT SA (SIREN `552100554`, inactive status `C`, nine management records). These are snapshots of observed test runs; live registry data can change.

[Telegram sendMessage](https://core.telegram.org/bots/api#sendmessage) is used for optional report delivery. The report includes the management-record count, not the individuals' names.

## Run locally

Requirements: Python 3, Git, and [Ollama](https://ollama.com/download) running locally. The commands below use PowerShell on Windows.

### 1. Install the project and model

```powershell
git clone https://github.com/abed-dvp/company-verification.git
Set-Location company-verification
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

Make sure Ollama is running. The local API is accessed at `http://localhost:11434`.

### 2. Configure optional Telegram delivery

```powershell
Copy-Item .env.example .env
```

Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in your local `.env` file if you want to send reports. For a private chat, message the bot first. Never commit your real credentials; `.env.example` contains only empty placeholders.

### 3. Run the workflow

```powershell
.\.venv\Scripts\python.exe ai_verification.py
```

Enter the CARREFOUR example above, or another company whose details you are authorized to check. The program asks for confirmation before contacting the registry and again before sending a Telegram message.

To test extraction alone or run the evaluation suites:

```powershell
.\.venv\Scripts\python.exe extract_company.py
.\.venv\Scripts\python.exe test_extraction.py
.\.venv\Scripts\python.exe test_decision_engine.py
```

### 4. Edit or inspect the decision table

Open `KYB-simulation.json` in the GoRules visual editor. Change the table, run the simulator against the four documented inputs, export the updated JDM to the project folder, and repeat the Python regression tests. No changes to `main.py` are needed for updates that preserve the input and output contract.

The original manual SIREN workflow is also available with `.\.venv\Scripts\python.exe main.py`. Unlike the AI workflow, it sends a Telegram report automatically after a matched lookup.

## Scope and next steps

This is an educational prototype, not a production KYB system. A passing result means only that the preliminary registry checks passed; it does not prove legitimacy, identify beneficial owners, perform sanctions screening, or approve customers. The current text guardrail accepts standalone, unspaced nine-digit identifiers and routes multiple distinct candidates to review. It does not guarantee that the number belongs to the applicant, or that prompt injection has been prevented.

LLM inference and rules evaluation are local: registry queries and optional Telegram delivery use external services. Use synthetic customer messages and public registry data for demonstrations. Before production use, add held-out and adversarial evaluation, robust input/output and failure handling, audit logging, privacy controls, and a formal human review workflow.
