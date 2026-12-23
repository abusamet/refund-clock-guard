<p align="center"><img src="assets/banner.svg" alt="Refund Clock Guard" width="100%"></p>

<h1 align="center">Refund Clock Guard</h1>
<p align="center"><strong>Every refund promise, on the clock — overdue, partial and mismatched refunds caught before the customer complains.</strong></p>

<p align="center">
<img src="https://img.shields.io/badge/license-MIT-blue" alt="License">
<img src="https://img.shields.io/badge/CI-GitHub%20Actions-green" alt="CI">
<img src="https://img.shields.io/badge/version-0.1.0-orange" alt="Version">
<img src="https://img.shields.io/badge/python-3.9%2B-yellow" alt="Python">
<img src="https://img.shields.io/badge/PRs-welcome-brightgreen" alt="PRs Welcome">
</p>

## Why This Exists

In Bangladesh F-commerce, the refund fight rarely starts with the money — it starts with a missed promise. A buyer is told "refund in a few days", the sheet is never checked again, and two weeks later the page has a public complaint, a refused next order, or worse. December 2026 seller guides keep repeating the same basics: state the refund rule up front, refund through the same channel the buyer paid with, and do it inside the window you promised.

Refund Clock Guard audits your refund sheet offline and puts every open refund on a clock: what is **overdue**, what is **due soon**, what was only **partially** refunded, what went back through the **wrong channel**, and which rows share a **duplicate TrxID** or are missing one entirely. Deadlines come from *your own* policy settings — the defaults (10 days standard, 3 days when you could not supply the product) are configurable starting points, not legal advice.

## Key Features

- **Deadline engine** — `promised_by` wins when set; otherwise the deadline is computed from `requested_at` plus your policy window, with a faster window for `unable_to_supply`, `out_of_stock`, `seller_cancelled`, and `late_delivery`.
- **Verdicts, most severe first** — `OVERDUE`, `DUPLICATE_TRX`, `PARTIAL`, `AMOUNT_EXCEEDS_PAID`, `DUE_SOON`, `CHANNEL_MISMATCH`, `MISSING_TRX`, `NEEDS_INFO`, `REJECTED`, `PAID_LATE`, `ON_TRACK`, `PAID_ON_TIME`.
- **Money at risk** — overdue amount, due-soon amount, and total open balance in taka.
- **Same-channel check** — flags refunds sent via a different channel than the buyer paid with (bKash/Nagad/Rocket/bank/card/cash, Bangla names understood).
- **Duplicate & missing TrxID detection** — the same transaction ID on two refunds, or a "completed" wallet refund with no TrxID at all.
- **Bangla-digit amounts**, masked phone numbers in every output, EN/BN customer drafts ready to send.
- **Text, JSON, and CSV reports**, plus `--strict` exit code `2` for scheduled jobs and CI.
- **Zero dependencies, fully offline** — your refund sheet never leaves your machine.

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Architecture" width="100%"></p>

Your CSV export flows into the deadline engine, which assigns a verdict and issues list to every refund, then renders EN/BN text, JSON, or CSV reports with masked customer drafts.

## Quick Start

```bash
git clone https://github.com/abusamet/refund-clock-guard.git
cd refund-clock-guard
python -m refund_clock_guard examples/refunds.csv --now 2026-12-23
```

Output:

```text
Refund audit: 5 refunds | overdue Tk 1,250 | open balance Tk 1,890
- R-101 [OVERDUE] order ORD-9001 0171***001 due Tk 1,250 deadline 2026-12-11
- R-103 [PARTIAL] order ORD-9003 0193***003 due Tk 800 deadline 2026-12-28 issues=partial_refund
- R-104 [DUE_SOON] order ORD-9004 0164***004 due Tk 640 deadline 2026-12-25 issues=channel_mismatch
- R-102 [PAID_ON_TIME] order ORD-9002 0182***002 due Tk 0 deadline 2026-12-23
- R-105 [PAID_ON_TIME] order ORD-9005 0155***005 due Tk 0 deadline 2026-12-25
```

More options:

```bash
python -m refund_clock_guard refunds.csv --lang bn
python -m refund_clock_guard refunds.csv --format json
python -m refund_clock_guard refunds.csv --policy-days 7 --fast-days 2 --strict
python -m pytest -q
```

### CSV format

`refund_id, order_id, customer_name, phone, reason, requested_at, promised_by, paid_amount, amount_due, amount_refunded, paid_channel, refund_channel, status, refunded_at, refund_trx, reject_reason`

Only `refund_id`, `requested_at` (or `promised_by`), and `amount_due` are essential; everything else sharpens the verdict. See `examples/refunds.csv` — all sample data is fictional.

## Agentic Prompts & Automation

- [`prompts/system_agent.md`](prompts/system_agent.md) — system prompt for an AI refund-operations assistant that works the queue in verdict order and never invents a TrxID or deadline.
- [`prompts/automation_workflow.md`](prompts/automation_workflow.md) — daily refund sweep: export, audit with `--strict`, send drafts with seller approval, reconcile TrxIDs.

## Roadmap

- Courier-return-triggered refund clocks (start the window when the parcel comes back).
- Weekly overdue-trend report from archived JSON.
- Optional sheet templates for common F-commerce trackers.

## Limitations

- Deadlines are your configured policy, not a legal determination; check current Bangladesh digital-commerce guidance for your obligations.
- It audits what your sheet says — it cannot verify a TrxID against bKash/Nagad/bank systems.
- One currency (BDT) and one refund row per order item; split refunds need separate rows.

## Contributing

Issues and pull requests are welcome. Keep it offline and dependency-free, add tests, and never commit real customer data. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT © 2026 Abu Samet Ibna Haque. See [LICENSE](LICENSE).
