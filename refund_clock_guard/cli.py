# SPDX-License-Identifier: MIT
"""CLI for Refund Clock Guard."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .core import audit, load_csv, parse_dt, render_csv, render_text

BAD={"OVERDUE","PARTIAL","DUPLICATE_TRX","AMOUNT_EXCEEDS_PAID","CHANNEL_MISMATCH"}

def main(argv=None):
    p=argparse.ArgumentParser(prog="refund-clock-guard",description="Audit refund promises against your own refund deadlines.")
    p.add_argument("csv",help="CSV of refunds (see examples/refunds.csv)")
    p.add_argument("--now",help="ISO timestamp to audit as of (default: now)")
    p.add_argument("--policy-days",type=int,default=10,help="default refund window in days")
    p.add_argument("--fast-days",type=int,default=3,help="window for unable-to-supply/seller-cancelled refunds")
    p.add_argument("--lang",choices=["en","bn"],default="en")
    p.add_argument("--format",choices=["text","json","csv"],default="text")
    p.add_argument("--strict",action="store_true",help="exit 2 if any refund is overdue/partial/mismatched/duplicated")
    a=p.parse_args(argv)
    report=audit(load_csv(Path(a.csv).read_text(encoding="utf-8")),
                 now=parse_dt(a.now) if a.now else None,
                 policy_days=a.policy_days, fast_days=a.fast_days)
    print(json.dumps(report,ensure_ascii=False,indent=2) if a.format=="json"
          else render_csv(report) if a.format=="csv" else render_text(report,a.lang))
    if a.strict and any(r["verdict"] in BAD for r in report["refunds"]):
        return 2
    return 0

if __name__=="__main__":
    sys.exit(main())
