# SPDX-License-Identifier: MIT
"""Refund Clock Guard core: offline audit of refund promises and deadlines.

Deadlines come from the seller's own policy settings (defaults are
configurable starting points, not legal advice). No network, no credentials.
"""
from __future__ import annotations
import csv, io, json, re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone

BN_DIGITS=str.maketrans("০১২৩৪৫৬৭৮৯","0123456789")
FAST_REASONS={"unable_to_supply","out_of_stock","seller_cancelled","late_delivery"}
DONE={"completed","sent","paid","refunded"}
OPEN={"pending","approved","processing","requested",""}

def parse_dt(value):
    v=(value or "").strip().translate(BN_DIGITS)
    if not v: return None
    v=v.replace("Z","+00:00")
    try:
        d=datetime.fromisoformat(v)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M","%d/%m/%Y","%d-%m-%Y"):
            try: d=datetime.strptime(v,fmt); break
            except ValueError: continue
        else: return None
    if d.tzinfo is None: d=d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)

def money(value):
    v=re.sub(r"[^0-9.\-]","",(value or "").translate(BN_DIGITS))
    try: return round(float(v),2) if v not in ("","-",".") else 0.0
    except ValueError: return 0.0

def mask_phone(phone):
    d=re.sub(r"\D","",(phone or "").translate(BN_DIGITS))
    if len(d)<7: return "***" if d else ""
    return d[:4]+"***"+d[-3:]

def norm_channel(v):
    v=(v or "").strip().lower()
    aliases={"bkash":"bkash","বিকাশ":"bkash","nagad":"nagad","নগদ":"nagad","rocket":"rocket","cash":"cash","cod":"cash","bank":"bank","card":"card"}
    return aliases.get(v,v)

@dataclass
class Refund:
    refund_id:str; order_id:str; customer_name:str; phone_masked:str; reason:str
    status:str; verdict:str; deadline:str; hours_left:float|None
    amount_due:float; amount_refunded:float; balance_due:float
    paid_channel:str; refund_channel:str; issues:list=field(default_factory=list)
    draft_en:str=""; draft_bn:str=""

def audit(rows, now=None, policy_days=10, fast_days=3, due_soon_hours=48):
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None: now=now.replace(tzinfo=timezone.utc)
    trx_seen=defaultdict(list)
    for r in rows:
        t=(r.get("refund_trx") or "").strip().upper()
        if t: trx_seen[t].append((r.get("refund_id") or "").strip())
    out=[]
    for r in rows:
        rid=(r.get("refund_id") or "").strip() or "(missing id)"
        reason=(r.get("reason") or "").strip().lower().replace(" ","_").replace("-","_")
        status=(r.get("status") or "").strip().lower()
        requested=parse_dt(r.get("requested_at"))
        promised=parse_dt(r.get("promised_by"))
        days=fast_days if reason in FAST_REASONS else policy_days
        deadline=promised or (requested+timedelta(days=days) if requested else None)
        due=money(r.get("amount_due") or r.get("refund_amount"))
        paid_total=money(r.get("paid_amount"))
        refunded=money(r.get("amount_refunded"))
        balance=round(max(due-refunded,0.0),2)
        pc,rc=norm_channel(r.get("paid_channel")),norm_channel(r.get("refund_channel"))
        refunded_at=parse_dt(r.get("refunded_at"))
        trx=(r.get("refund_trx") or "").strip().upper()
        issues=[]
        if not requested and not promised: issues.append("missing_dates")
        if paid_total and due>paid_total: issues.append("amount_exceeds_paid")
        if pc and rc and pc!=rc: issues.append("channel_mismatch")
        if status in DONE and balance>0: issues.append("partial_refund")
        if status in DONE and rc not in ("","cash") and not trx: issues.append("missing_trx")
        if trx and len(trx_seen[trx])>1: issues.append("duplicate_trx")
        if status=="rejected" and not (r.get("reject_reason") or "").strip(): issues.append("rejected_without_reason")
        hours_left=round((deadline-now).total_seconds()/3600,1) if deadline else None
        # verdict, most severe first
        if "duplicate_trx" in issues: verdict="DUPLICATE_TRX"
        elif "amount_exceeds_paid" in issues: verdict="AMOUNT_EXCEEDS_PAID"
        elif status=="rejected": verdict="REJECTED"
        elif status in DONE and balance>0: verdict="PARTIAL"
        elif status in DONE:
            verdict="PAID_LATE" if (deadline and refunded_at and refunded_at>deadline) else "PAID_ON_TIME"
            if "channel_mismatch" in issues: verdict="CHANNEL_MISMATCH"
            elif "missing_trx" in issues: verdict="MISSING_TRX"
        elif deadline and now>deadline: verdict="OVERDUE"
        elif deadline and hours_left is not None and hours_left<=due_soon_hours: verdict="DUE_SOON"
        elif not deadline: verdict="NEEDS_INFO"
        else: verdict="ON_TRACK"
        name=(r.get("customer_name") or "").strip() or "Customer"
        dl=deadline.date().isoformat() if deadline else "the promised date"
        draft_en=(f"Hello {name}, your refund of Tk {balance:,.0f} for order "
                  f"{(r.get('order_id') or '').strip()} is scheduled by {dl} via {rc or pc or 'your original payment channel'}. "
                  f"We will share the transaction ID once sent. Sorry for the wait.")
        draft_bn=(f"আসসালামু আলাইকুম {name}, আপনার অর্ডার {(r.get('order_id') or '').strip()}-এর "
                  f"৳{balance:,.0f} রিফান্ড {dl}-এর মধ্যে {rc or pc or 'আপনার মূল পেমেন্ট চ্যানেলে'} পাঠানো হবে। "
                  f"পাঠানোর পর ট্রান্সঅ্যাকশন আইডি জানিয়ে দেওয়া হবে। অপেক্ষার জন্য দুঃখিত।")
        out.append(Refund(rid,(r.get("order_id") or "").strip(),name,mask_phone(r.get("phone")),
            reason,status or "pending",verdict,deadline.isoformat() if deadline else "",
            hours_left,due,refunded,balance,pc,rc,issues,draft_en,draft_bn))
    order={"OVERDUE":0,"DUPLICATE_TRX":1,"PARTIAL":2,"AMOUNT_EXCEEDS_PAID":3,"DUE_SOON":4,
           "CHANNEL_MISMATCH":5,"MISSING_TRX":6,"NEEDS_INFO":7,"REJECTED":8,"PAID_LATE":9,
           "ON_TRACK":10,"PAID_ON_TIME":11}
    out.sort(key=lambda x:(order.get(x.verdict,99), x.hours_left if x.hours_left is not None else 1e9))
    counts=Counter(x.verdict for x in out)
    summary={"total":len(out),"by_verdict":dict(sorted(counts.items())),
        "overdue_amount":round(sum(x.balance_due for x in out if x.verdict=="OVERDUE"),2),
        "open_balance_due":round(sum(x.balance_due for x in out if x.status not in DONE and x.status!="rejected"),2),
        "due_soon_amount":round(sum(x.balance_due for x in out if x.verdict=="DUE_SOON"),2),
        "policy_days":policy_days,"fast_days":fast_days}
    return {"summary":summary,"refunds":[asdict(x) for x in out]}

def load_csv(text):
    return list(csv.DictReader(io.StringIO(text)))

def render_text(report, lang="en"):
    s=report["summary"]
    if lang=="bn":
        lines=[f"রিফান্ড অডিট: মোট {s['total']}টি | ওভারডিউ ৳{s['overdue_amount']:,.0f} | খোলা বকেয়া ৳{s['open_balance_due']:,.0f}"]
    else:
        lines=[f"Refund audit: {s['total']} refunds | overdue Tk {s['overdue_amount']:,.0f} | open balance Tk {s['open_balance_due']:,.0f}"]
    for r in report["refunds"]:
        lines.append(f"- {r['refund_id']} [{r['verdict']}] order {r['order_id']} {r['phone_masked']} "
                     f"due Tk {r['balance_due']:,.0f} deadline {r['deadline'][:10] or '-'}"
                     + (f" issues={','.join(r['issues'])}" if r["issues"] else ""))
    return "\n".join(lines)

def render_csv(report):
    buf=io.StringIO(); fields=["refund_id","order_id","verdict","deadline","hours_left","amount_due","amount_refunded","balance_due","paid_channel","refund_channel","issues"]
    w=csv.DictWriter(buf,fieldnames=fields); w.writeheader()
    for r in report["refunds"]:
        row={k:r[k] for k in fields}; row["issues"]=";".join(r["issues"]); w.writerow(row)
    return buf.getvalue().strip()
