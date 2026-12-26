# NDR Rescue · Step 2

A guided Python build for the Dellivery pilot. This version adds customer replies, confirmation, a saved timeline and an operations desk. The home page starts in isolated practice mode. All practice shipments are synthetic.

## 1. Open the new app on Windows

Use Extract All on the Step 2 ZIP. Keep the old project as a backup. In the Command Prompt where Step 1 is running, press Ctrl+C once. Keep the virtual environment active. Change to the folder that contains run.cmd and main.py. For the default Downloads location use these commands.

~~~bat
cd /d "%USERPROFILE%\Downloads\NDR-Rescue-Step-2"
run.cmd
~~~

If your extraction folder differs, open the folder containing run.cmd in File Explorer and double-click run.cmd. It uses your active environment or creates a local .venv. The script installs requirements and starts the server. To run it manually from an activated environment, use the following commands.

~~~bat
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --no-access-log
~~~

Open [the delivery desk](http://127.0.0.1:8000). Use Ctrl+F5 if you see the old page. The original [opening-message preview](http://127.0.0.1:8000/preview) is still available. Python 3.10+ is required. The automated checks used Python 3.12.

## 2. Run one conversation

1. Choose New chat, Customer unreachable and Hinglish.
2. On 26 December 2026, type **Kal shaam**. The 27th is Sunday. Check that the app asks for a valid date. Dates use India time.
3. Type **Parso shaam**. On the 26th this means 28 December in the evening. On other dates choose one of the suggested date buttons and press Send.
4. Open Timeline. At this stage the proposal is awaiting confirmation. Type **Haan** and send it. Look for exactly one simulated reattempt. Refresh the page and check that it remains.
5. Start a fresh chat for each new exercise. Try **STOP**, **Can I pay online?**, or **Flat 12, Park Road, near City Library, PIN 600017**. PIN 999999 is deliberately rejected in practice. Only the sandbox can check actual serviceability.
6. Choose Take over. The operator can now respond. Switch roles to act as a customer. Resume bot hands the chat back. STOP still applies during takeover.

No login or key is needed in practice. All tabs in the same browser profile and origin use the same workspace. An incognito window gets a different one. Use fictional values. The browser displays the submitted messages.

## 3. Understand one code path

| File | What to follow |
| --- | --- |
| index.html | Send posts a message. The desk reloads the history and metrics. |
| main.py | Routes requests and separates practice, operations and evaluation access. |
| agent.py | decide reads a message and returns a reply or signals an approved action. |
| intent.py | A small nearest-neighbour classifier compares character triples locally. It never writes to TMS. |
| phrases.py and greetings.py | Choose the reply in English, Hindi, Hinglish or Tamil. |
| workflow.py | receive checks opt-out and takeover. apply_pending sends a confirmed action. tick handles reminders and retries. |
| storage.py | Encrypt and save the case in SQLite so the same decision can survive a restart. |
| tms.py | Convert a decision to an HTTP request. Retry with the same action ID. |

**First walkthrough question** — What happens if the TMS books the slot and the reply is lost? Follow receive → save → apply_pending → TMS.request. Find where the unique action ID is made. Explain why making a new ID inside the retry loop would be wrong.

## 4. Test locally

From the project folder with the virtual environment active, stop the server with Ctrl+C or open a second activated terminal.

~~~bat
python -m unittest discover -s tests -v
python evaluate.py "%USERPROFILE%\Downloads\1797841775583-dellivery_pack_v1.1.zip"
python cost.py 360 45
~~~

The second command reads the original [pilot ZIP](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797841775583-dellivery_pack_v1.1.zip) without extracting it. Adjust its path if needed. The cost command uses illustrative numbers. Enter actual total spend and verified rescues to report rupees per rescue. A booking is not proof of delivery.

**Local verification on 26 Dec 2026** — 18 tests passed. The offline harness matched 300/300 supplied scripts after development on the same examples. It freezes the calendar on Monday 21 December, uses simulated serviceability and checks action labels, slot/date, address fields, rejected PIN corrections and the no-reply flow. It does not grade tone, live integration or unseen messages. Local HTTP checks exercised all five failure reasons. This is a development score, not an independent accuracy estimate.

## 5. Connect the sandbox separately

1. Keep .env private. If no .env exists, copy .env.example to .env in this folder. Never overwrite an existing key. Run **python sandbox.py** once to provision a personal sandbox or reuse TMS_API_KEY. The key stays in .env. If tenant creation returns 500, continue in practice and try again later.
2. Set ENABLE_EVAL=true in .env. Set OPS_TOKEN to a long, random private value if you need the sandbox operations view. Restart the server. No shared test password is bundled. The public demo exposes takeover without access to sandbox cases.
3. In a second activated terminal run **python smoke.py** to exercise the first endpoint with your sandbox. It only reads remote shipment data. Open Ops access and use your private OPS_TOKEN to inspect the resulting chat. Sending confirmed changes in sandbox mode can update the mock TMS.
4. Optional feed ingestion uses POLL_TMS=true and TMS_API_KEY. Polling is off by default so the 2,000-case backlog does not consume the test quota. Each evaluator supplies a separate key. Never paste keys into issues, screenshots, public files or chat.

The two required POST routes are registered only when ENABLE_EVAL=true. The first accepts awb and tms_api_key. The second accepts text and waits for the write attempt before returning.

- /api/eval/conversations
- /api/eval/conversations/{id}/messages

The developer sandbox returned HTTP 500 during Step 2 tenant creation. Step 1 had verified the remote read and pagination. New writes were tested against simulated TMS responses only. Verify the remote shipment timeline before submission.

## 6. Deployment and submission

A Dockerfile is included for a single persistent Python service. A static host cannot run these endpoints. Set PORT if required by the provider. Mount a persistent volume at /data and store STORAGE_KEY in host secrets before first startup. Generate a Fernet key in a private terminal with the command below. Never commit it. Keep the key stable across redeployments.

~~~bat
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
~~~

Use one worker. Enable evaluation on the deployment, use HTTPS and keep the service awake through 31 January 2027. Test /health, the home page, both evaluation hooks and shipment timelines. APP_URL for smoke.py must point only at your own trusted HTTPS service. Use a fresh incognito session. This build has not been published or submitted.

Use a single public GitHub repo created within the challenge window. If you already have one, update it after reviewing the changes. Keep the Git history and your .env file. Do not commit private credentials, data/, pilot files, the virtual environment or the ZIP. Make genuine commits as you work. Do not backdate them. Read docs/discovery.md and ARCHITECTURE.md before a walkthrough. Submit only once you have checked both links, understand the code and can make the declaration honestly.

## Feature status and limitations

- Working locally — practice chat, stored case history, language and intent rules, date validation, consent, dashboard, human replies, reminders, manual cost calculation and offline replay.
- Implemented with simulated write tests — evaluator routes, retries, stable action keys, opt-out, PIN lookup and TMS mutation code. Remote writes and deployment remain unverified.
- Limited — chat language detection and address extraction are heuristic. The original city is retained. The schedule uses whole days with three named slots, without courier-specific time cutoffs. No actual WhatsApp, voice, brand settings, generative LLM or payment collection. The TMS is responsible for any payment link.
- Safety — templates avoid financial promises. No external AI prompts or message-body logs. STOP suppresses subsequent messages immediately with no separate acknowledgement. The sample notes suggest one acknowledgement, but the client explicitly prohibits further contact. Consent is per shipment in this prototype. Add cross-shipment suppression and formal access controls before any real rollout.

## AI usage log

- 23 Dec 2026 — ChatGPT/Codex reviewed the client pack, generated the starter and tests, and checked sandbox reads.
- 26 Dec 2026 — ChatGPT/Codex extended the starter with chat, local intent matching, SQLite storage, a desk, documentation and tests. The supplied examples guided rule fixes. Record your own edits, checks and decisions before submission.
