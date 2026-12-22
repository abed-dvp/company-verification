# AI-Assisted Company Verification

A proof of concept for automating preliminary Know Your Business (KYB) checks during business onboarding.

**Results at a glance:** **4** routine activities automated · **3/4 → 4/4** successful AI extraction scenarios after prompt refinement · **4/4** decision-rule scenarios passed (small development test set).

- **Problem:** Compliance specialists manually read customer messages, search official registers, compare company information and document findings.
- **Solution:** Automate data extraction, registry lookup, preliminary screening and report generation. Flag uncertain cases for human review.
- **Expected business impact:** **5 → 2 minutes per eligible case**, a potential **60% reduction in handling time**, equivalent to **5 working hours saved per 100 eligible cases**. *Illustrative assumptions, not measured savings.* The approach is designed to improve consistency and free up specialist time for complex cases.
- **Validated outcome:** Successfully matched a real company record (CARREFOUR) and generated the expected preliminary verification report. A separate conflicting-identifier test stopped for manual review.

**Implementation:** Qwen3 & Ollama · French company registry API · GoRules · Python · Telegram API

## From customer message to preliminary decision

**Example customer message** (synthetic request using a real public company record):

> The applicant company is CARREFOUR, based in Massy, France. Our SIREN is 652014051.

**Verification objective:** Do the company name and registration number match the official record? Is the company active? Are management records available?

### Before vs. after

**Before — manual process**

```mermaid
flowchart LR
    M1["Read message"] --> M2["Open registry"] --> M3["Search and match ID"] --> M4["Check status and managers"] --> M5["Write report"]
    classDef manual fill:#fff4df,stroke:#b7791f,color:#663c0c
    class M1,M2,M3,M4,M5 manual
```

**After — AI-assisted process**

```mermaid
flowchart LR
    A1["AI extracts name and ID"] --> A2["Validate and confirm lookup"]
    A2 --> A3["API retrieves official data"]
    A3 --> A4["Match identity and apply rules"]
    A4 --> A5["Preliminary report"]
    A2 -->|Uncertain input| X["Manual review"]
    A4 -->|Mismatch or exception| X
    classDef auto fill:#e7f3ff,stroke:#2563eb,color:#163d76
    classDef human fill:#fff4df,stroke:#b7791f,color:#663c0c
    classDef outcome fill:#e3f4e8,stroke:#27824b,color:#174b2d
    class A1,A3,A4 auto
    class A2,X human
    class A5 outcome
```

**Blue:** automated work · **Amber:** human involvement · **Green:** preliminary report

The manual baseline is illustrative and has not been measured in a production environment. The compliance specialist confirms the registry lookup; uncertain cases stop for human review. Initial Check Passed is not customer approval.

### What the compliance specialist receives

| Field | Observed result |
| --- | --- |
| Company | CARREFOUR |
| Registration ID (SIREN) | 652014051 |
| Registry status | Active (`A`) |
| Management records | 17 |
| Preliminary outcome | **Initial Check Passed** |

**Development checks:** 4/4 extraction scenarios passed after prompt refinement, and 4/4 decision-rule scenarios passed. A conflicting-identifier test stopped before the registry lookup. These small tests demonstrate the prototype's behavior, not production-level accuracy. Reports can optionally be delivered to a reviewer via Telegram after confirmation.

## Expected business impact

| Dimension | Manual process | AI-assisted process |
| --- | --- | --- |
| Compliance specialist effort | Read, copy, search, check and record each case manually | Confirm lookup; review a generated report and investigate exceptions |
| Consistency | Checks may vary between compliance specialists | The same version-controlled rules are applied to each matched record |
| Risk control | The compliance specialist must recognize uncertainty during manual handling | Ambiguous data and identity mismatches are flagged for manual review |
| Process changes | Update instructions and train compliance specialists | Edit and test the centralized decision table, with appropriate review |
| Scalability | More cases require additional repetitive work | Automate routine checks while retaining human oversight |

**Illustrative time-saving scenario — not a measured result**

| | Manual | AI-assisted |
| --- | ---: | ---: |
| Assumed handling time per eligible case | 5 min | 2 min |
| Assumed handling time for 100 eligible cases | 500 min | 200 min |

Under these assumptions, the workflow could save **5 working hours per 100 eligible cases (60%)**. A real pilot would measure handling time, manual-review rates, extraction errors and incorrectly passed cases before making any operational efficiency claim. Exception-handling time is not included in this example.

The potential operational impact is distinct from the observed prototype tests.

## Tools and their purpose

| Tool | What it does for the process |
| --- | --- |
| Local AI (Qwen3 + Ollama) | Turns customer text into structured company details without a cloud LLM API |
| [French company registry API](https://recherche-entreprises.api.gouv.fr/docs/) | Retrieves official registration data in place of manual website searches |
| GoRules / ZEN | Applies editable, deterministic business rules |
| Python | Connects the steps and handles uncertain inputs |
| Telegram API | Optionally delivers the preliminary report to a reviewer |

**Design principle:** use AI to interpret text, official sources to establish facts, deterministic rules to apply screening criteria, and humans to oversee exceptions. The current implementation covers French SIREN registrations; the workflow can be adapted to other registry providers. It does not provide complete KYB or customer approval.

---

## Technical documentation

<details>
<summary><strong>Architecture, implementation and source files</strong></summary>

### Detailed execution flow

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

</details>

<details>
<summary><strong>Evaluation results, local model benchmark and decision rules</strong></summary>

### Prompt engineering and evaluation

The initial extraction prompt produced readable prose but lacked a predictable output contract. A structured prompt produced JSON, yet an injected instruction caused the model to return the wrong number. The revised prompt separates trusted system instructions from customer text, specifies a fail-closed behavior, uses a JSON Schema, and refines the ambiguity rule through few-shot examples.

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

### Local inference benchmark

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

### Rule-based decisioning with GoRules

The initial version used hard-coded Python conditions. The revised version separates registry access, extraction, and business rules. A three-node decision graph (Request → Decision Table → Response) was created using the [GoRules visual editor](https://editor.gorules.io/), exported as a JSON Decision Model (JDM), and integrated into Python with the open-source [ZEN Engine](https://github.com/gorules/zen).

The decision table uses a **first-match** policy: specific rules are evaluated in order before a catch-all manual review rule. It receives the registry status and management-record count, not the LLM's opinion. The model file is version-controlled; the table can be changed and exported without rewriting the Python decision logic. Proposed changes should be reviewed and regression-tested before use. Engine evaluation errors return a manual-review result.

The approach is transferable to other rules engines; this implementation uses and tests GoRules.

### Registry checks and decision table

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

The earlier manual-input workflow also produced a manual-review report for PEUGEOT SA (SIREN `552100554`, inactive status `C`, nine management records). These are observed snapshots; live registry data can change. [Telegram sendMessage](https://core.telegram.org/bots/api#sendmessage) is used for optional delivery. The report includes the management-record count, not the individuals' names.

</details>

<details>
<summary><strong>Installation and reproduction</strong></summary>

### Run locally

Requirements: Python 3, Git, and [Ollama](https://ollama.com/download) running locally. The commands below use PowerShell on Windows.

#### 1. Install the project and model

```powershell
git clone https://github.com/abed-dvp/company-verification.git
Set-Location company-verification
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen3:4b-instruct-2507-q4_K_M
```

Make sure Ollama is running. The local API is accessed at `http://localhost:11434`.

#### 2. Configure optional Telegram delivery

```powershell
Copy-Item .env.example .env
```

For optional Telegram reports, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in the local `.env` file. For a private chat, message the bot first. Never commit real credentials; `.env.example` contains only empty placeholders.

#### 3. Run the workflow

```powershell
.\.venv\Scripts\python.exe ai_verification.py
```

Enter the CARREFOUR example in the customer journey above, or another company whose details are authorized for verification. The program asks for confirmation before contacting the registry and again before sending a Telegram message.

To test extraction alone or run the evaluation suites:

```powershell
.\.venv\Scripts\python.exe extract_company.py
.\.venv\Scripts\python.exe test_extraction.py
.\.venv\Scripts\python.exe test_decision_engine.py
```

#### 4. Edit or inspect the decision table

Open `KYB-simulation.json` in the GoRules visual editor. Change the table, run the simulator against the four documented inputs, export the updated JDM to the project folder, and repeat the Python regression tests. No changes to `main.py` are needed for updates that preserve the input and output contract.

The original manual SIREN workflow is also available with `.\.venv\Scripts\python.exe main.py`. Unlike the AI workflow, it sends a Telegram report automatically after a matched lookup.

</details>

<details>
<summary><strong>Prototype limitations and production considerations</strong></summary>

### Scope and next steps

This is an educational prototype, not a production KYB system. A passing result means only that the preliminary registry checks passed; it does not prove legitimacy, identify beneficial owners, perform sanctions screening, or approve customers. The current text guardrail accepts standalone, unspaced nine-digit identifiers and routes multiple distinct candidates to review. It does not guarantee that the number belongs to the applicant, or that prompt injection has been prevented.

LLM inference and rules evaluation are local: registry queries and optional Telegram delivery use external services. Use synthetic customer messages and public registry data for demonstrations. Before production use, add held-out and adversarial evaluation, robust input/output and failure handling, audit logging, privacy controls, and a formal human review workflow.

</details>
