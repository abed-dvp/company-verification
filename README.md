# Company Verification Automation

A Python command-line tool for a preliminary company check. Enter a French company’s nine-digit **SIREN** and the tool looks up its registry record, applies two screening rules, and sends a short report to Telegram.

## Why start with a registration number?

A search for **CARREFOUR** returned two records with the same name but different SIRENs, `652014051` and `503932568`. Selecting the first name match could send a reviewer a report about the wrong company.

The tool searches by SIREN and checks that the first result carries the exact ID entered. Once it finds a match, it answers two questions a reviewer would otherwise need to check in the registry:

- Is the company listed as active?
- Does the record include any management information?

## How it works

```mermaid
flowchart TD
    A["Enter a SIREN"] --> B["GET · French company registry"]
    B --> C{"First result matches the SIREN?"}
    C -->|No| D["Stop · Company not found"]
    C -->|Yes| E["Check status and count management records"]
    E --> F["POST · Send report to Telegram"]
```

[verify_company()](main.py) reads the JSON response from the [French government’s company search API](https://recherche-entreprises.api.gouv.fr/docs/). It applies the following rules in order. The first matching rule determines the result.

| Registry data | Report outcome |
| --- | --- |
| Status is anything other than `A` | Manual Review – Company not active |
| Status is `A`, but management records are missing or empty | Manual Review – Missing management data |
| Status is `A` and at least one management record exists | Initial Check Passed |

`send_notification()` sends the summary through Telegram’s [sendMessage](https://core.telegram.org/bots/api#sendmessage) endpoint. The report includes the record count and omits individual managers’ names.

## Example results

Two runs illustrate why the order of the rules matters. PEUGEOT SA had nine management records, but its inactive status triggered manual review.

| Company | SIREN | Status | Management records | Result |
| --- | --- | --- | ---: | --- |
| CARREFOUR | `652014051` | A | 17 | Initial Check Passed |
| PEUGEOT SA | `552100554` | C | 9 | Manual Review – Company not active |

These are snapshots from test runs. Live registry data can change.

**Example Telegram message**

```text
Company Verification Report

Company: PEUGEOT SA
Registration ID: 552100554
Status: C
Management records: 9
Result: Manual Review - Company not active
```

> **Scope:** This educational prototype demonstrates one step in a Know Your Business (KYB) workflow. A passing result means only that the two checks above passed. The tool does not verify ownership, screen sanctions lists, or approve customers.

## Run locally

You’ll need Python 3, Git, a Telegram bot token, and the ID of a chat where the bot can send messages. For a private chat, message the bot first. The commands below use PowerShell on Windows.

### 1. Install the project

```powershell
git clone https://github.com/abed-dvp/company-verification.git
Set-Location company-verification
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Configure Telegram

```powershell
Copy-Item .env.example .env
```

Set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in your local `.env` file. Keep credentials out of Git and leave `.env.example` blank.

### 3. Run a check

```powershell
.\.venv\Scripts\python.exe main.py
```

Enter `652014051` at the prompt to try the Carrefour example. Each matched lookup sends a real message to the configured Telegram chat. If there is no exact match in the first result, the program prints `Company not found` and sends no message.
