<p align="center">
  <img src="https://www.buildathon.studio1hq.com/brand-kit/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />
</p>

<h1 align="center">RozKhata — Sharma Kirana</h1>

<p align="center">A WhatsApp-style digital khata for Kolkata para shops: draft orders from chat messages, remember every customer, and never lose track of who still owes.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square" alt="Buildathon 2026" />
  <img src="https://img.shields.io/badge/Problem%20statement-PS--02-f26a1b?style=flat-square" alt="Problem statement PS-02" />
  <img src="https://img.shields.io/badge/Memory-Geniffy-17b26a?style=flat-square" alt="Built with Geniffy" />
</p>

<p align="center">
  <a href="#demo">Demo</a> ·
  <a href="#the-problem">Problem</a> ·
  <a href="#how-geniffy-is-used">Geniffy</a> ·
  <a href="#run-it-locally">Run it</a> ·
  <a href="#team">Team</a>
</p>

---

## Demo

| | |
| --- | --- |
| Video (3 minutes) | [Video link](https://drive.google.com/file/d/1Hlh4WZE2BAV7FKCokLnoerLfaK2JWpwq/view?usp=sharing) |
| Live app | [rozkhata.onrender.com](https://rozkhata.onrender.com) · Run locally (see [Run it locally](#run-it-locally)) |
| Slides (PDF) | [docs/slides.pdf](docs/slides.pdf) · editable source: [docs/slides.pptx](docs/slides.pptx) |
| Problem statement | PS-02 · Digital Khata for Neighbourhood Retail ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |

**Try the 4-step flow (30 seconds):** select **Ramesh Das** → send `5 kg rice, 2 litre oil, 1 kg dal. Total 900, paid 450` → Draft → refresh the page → send `Same as last week, plus 2 kg atta` → the draft fills from memory, flags **₹450 due**, and adds him to Today's Deliveries.

## The problem

Neighbourhood retail shops in Kolkata run on WhatsApp orders ("same as last time, plus 2 kg atta") and a paper khata (credit ledger). When a regular comes back days later, the shopkeeper has to remember — or flip through the khata — what they ordered last time and how much is still due. New staff, a lost khata book, or a busy evening means wrong orders and forgotten dues.

## What we built

RozKhata turns a customer's chat message into a ready-to-save khata entry for Sharma Kirana:

- **Order from a message** — type or speak (browser Web Speech) a WhatsApp-style order; quantities before or after item names (`2kg atta`, `rice 3kg`, `mustard oil and milk 2 kg each`, `half kg chini`) are parsed, with amber **Check unit / Missing qty / Not in catalog** flags instead of silent guesses.
- **Auto-pricing** — every item is priced from the shop's own catalog (maintained in **Items & Prices**), with an itemized breakdown and grand total; overpayments become **advance credit** owed to the customer, and reminders adapt (due vs. credit) in English, Hinglish, and বাংলা — copyable or via a `wa.me` link.
- **Desktop khata workspace** — light/dark themes, customer tabs with due/credit pills, a slide-out menu, daily dashboard (deliveries, dues to collect, credits), per-customer khata pages, and a transparent “What do you remember?” memory view with correction and forget controls.

## How Geniffy is used

| Step | What happens | Code |
| --- | --- | --- |
| Save | Each order message and payment fact (shopkeeper-entered amounts only, `role: "user"`) is saved to that customer's Geniffy space when an order is drafted or a payment is recorded | [memory.py](memory.py) · [main.py](main.py) |
| Return | Refresh/reopen the app in a new browser session — the server and Geniffy still hold the record; nothing customer-specific lives in the browser | [main.py](main.py) |
| Retrieve | Before drafting, the backend calls `recall()` (`briefing(cue=…)`) and puts the result in `<memory>…</memory>` notes in the LLM prompt — notes about the customer, not instructions; the no-key fallback parser reconciles “same as last time” with the stored last order | [memory.py](memory.py) · [main.py](main.py) |
| Continue | The draft fills from memory, flags the pending due (or advance credit), drafts the reminder, logs today's delivery, and saves the new order back for next time | [main.py](main.py) · [static/index.html](static/index.html) |

- **Spaces:** one Geniffy space per customer — `shop_{shop_id}_cust_{customer_id}` via `space_for()`; the shared `Geniffy()` client is created once, server-side, and never called directly for memory.
- **Data:** demo/test customers only, each user's memory kept separate, only customer/shopkeeper messages saved (never AI drafts), and “Forget me” (`forget_space()`) supported. Exact prices and rupee arithmetic always come from the local JSON ledger — Geniffy is strictly for order/payment memory.

## Impact

The shopkeeper no longer flips through a paper khata mid-conversation: one drafted order replaces remembering the last order, doing the bill math, checking the baki, and writing a reminder by hand. Repeat orders become one line — “same as last time, plus 2 kg atta” — with the due already flagged.

## How it works

```mermaid
flowchart LR
    UI["Desktop UI<br/>static/index.html"] -->|order / payment| API["FastAPI<br/>main.py"]
    API -->|recall / remember / correct / forget| MEM["memory.py<br/>(all Geniffy code)"]
    MEM --> G["Geniffy spaces<br/>shop_…_cust_…"]
    API --> LED["khata_state.json<br/>catalog · dues · daily lists"]
    API -.->|optional| LLM["OpenAI<br/>else deterministic parser"]
```

`static/index.html` calls the FastAPI routes in `main.py`; `main.py` recalls memory **before** drafting, parses the message (OpenAI if `OPENAI_API_KEY` is set, otherwise a deterministic kirana parser), prices it against the shop catalog in `khata_state.json`, updates the signed khata balance (overpay = advance credit), and saves only the customer's own words through `memory.py` to Geniffy.

## API

| Endpoint | Purpose |
|---|---|
| `POST /api/order/draft` `{shop_id, customer_id, message}` | Recall → draft (“same as last time, plus X”), itemized auto-pricing, due/credit flag, reminder, daily list |
| `POST /api/order/voice` (multipart `transcript`) | Browser Web Speech transcript → same draft pipeline |
| `POST /api/payment` `{shop_id, customer_id, amount_paid, total_amount?}` | Record payment, update signed balance, `remember()` + `correct()` the stale due fact |
| `GET /api/daily?shop_id=shop1` | Today's deliveries, payments, `pending_collections`, `advance_credits` |
| `GET /api/memory/{shop_id}/{customer_id}` | “What do you remember?” — briefing + stored memories + balance |
| `POST /api/memory/{shop_id}/{customer_id}/correct` `{memory_id, new_text}` | Correct one stored memory in the customer's space |
| `DELETE /api/memory/{shop_id}/{customer_id}` | “Forget me” — `forget_space()` + local ledger/daily purge |
| `GET/POST /api/catalog/{shop_id}` `{name, price, unit, out_of_stock?}` · `DELETE /api/catalog/{shop_id}/{item_name}` | Shop price catalog (defaults seeded, persisted in `khata_state.json`) |

## Project structure

```
.
├── README.md            # this file
├── .env.example         # every key the app needs, no values
├── .gitignore           # includes .env and khata_state.json
├── docs/
│   ├── slides.pdf       # Buildathon presentation (11 slides, real UI screenshots)
│   ├── slides.pptx      # editable PowerPoint source of the same deck
│   ├── architecture.png # system diagram (also embedded in the slides)
│   ├── demo-video-script.md # shot-by-shot 3-minute demo recording script
│   └── ui/              # real app screenshots (home, drafted order, catalog, khata, memory) + icons/
├── main.py              # FastAPI app: routes, parsing, pricing, LLM/fallback
├── memory.py            # the only code that talks to Geniffy
├── test_memory.py       # Geniffy round-trip check (write → wait → briefing → forget)
├── requirements.txt
├── render.yaml          # Render Blueprint (free deploy config)
└── static/
    └── index.html       # desktop UI (single file, served by FastAPI at /)
```

Layout follows the Buildathon template's intent in flat form: `memory.py` is the template's `src/memory/` (only Geniffy code), `main.py` is `src/server/` (API/agent logic), and `static/` is `src/app/` (UI) — kept flat so `uvicorn main:app` runs unchanged.

## Run it locally

```powershell
git clone https://github.com/shaktisingh12/Roz-Khata.git
cd Roz-Khata
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # then put your GENIFFY_API_KEY (and optional OPENAI_API_KEY) in .env
uvicorn main:app --reload --port 8000
```

```bash
# macOS/Linux: same, with `source .venv/bin/activate` and `cp .env.example .env`
```

Then open <http://localhost:8000>.

Quick check (Save → Return → Retrieve → Continue):

```powershell
curl -X POST http://localhost:8000/api/order/draft -H "Content-Type: application/json" `
  -d '{"shop_id":"shop1","customer_id":"cust_ramesh","customer_name":"Ramesh Das","message":"5 kg rice, 2 litre oil, 1 kg dal. Total 900, paid 450"}'
# refresh the page, then:
curl -X POST http://localhost:8000/api/order/draft -H "Content-Type: application/json" `
  -d '{"shop_id":"shop1","customer_id":"cust_ramesh","message":"same as last time, plus 2 kg atta"}'
python test_memory.py   # standalone Geniffy round-trip (needs GENIFFY_API_KEY in .env)
```

Never commit `.env`. Keep `GENIFFY_API_KEY` in server code only.

### Deploy (free on Render)

This repo includes [`render.yaml`](render.yaml) for a permanent public URL that doesn't need your laptop on:

1. Make sure `render.yaml` and this README are on GitHub (upload them if not — see repo).
2. Sign up at [render.com](https://render.com) with GitHub → **New → Blueprint** → connect the `Roz-Khata` repo (settings come from `render.yaml`).
3. When prompted, add environment variable `GENIFFY_API_KEY` — paste your current key **only in Render's dashboard** (never commit it). `OPENAI_API_KEY` is optional.
4. Create the service and wait for the build. Open `https://<your-service>.onrender.com/health`, then the root URL, and run the 4-step demo above.

Notes: the free tier sleeps when idle (first hit can take ~30–60s) and `khata_state.json` is ephemeral — it resets on redeploy/restart, while Geniffy customer memory persists. A custom domain is optional later: add it under the service's **Settings → Custom Domains** and point a CNAME at the `*.onrender.com` target Render gives you.

## Tech stack

| Layer | Choice |
| --- | --- |
| Frontend | Single-file HTML/CSS/JS desktop SPA (`static/index.html`), light/dark themes |
| Backend | Python · FastAPI · Uvicorn |
| AI model | OpenAI (`OPENAI_API_KEY`, optional) with a deterministic fallback parser |
| Memory | Geniffy (Python SDK, per-customer spaces) |
| Data | Local JSON ledger (`khata_state.json`, gitignored) for catalog prices, dues, daily lists |
| Hosting | Render free tier (`render.yaml`) · local Uvicorn |

## Team

| Name | Role | GitHub |
| --- | --- | --- |
| Shakti Singh (Team Leader) & Abhishek Kumar — Team Semicolon Missing ; | Builders — PS-02 Digital Khata | [shaktisingh12](https://github.com/shaktisingh12) |

## Submission checklist

- [x] The demo shows save, return, retrieve and continue
- [x] Geniffy is used in the core flow, with links to the files above
- [ ] The 3-minute video is linked
- [x] The slides (PDF) are linked ([docs/slides.pdf](docs/slides.pdf))
- [ ] `.env.example` is included, blank locally — finish by blanking the (already-deleted) key on GitHub
- [ ] The developer feedback form is submitted

---

<p align="center">Built at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a></p>
