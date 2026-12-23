from datetime import datetime, timezone
from refund_clock_guard.core import audit, load_csv, mask_phone, render_csv, render_text
NOW=datetime(2026,12,23,tzinfo=timezone.utc)
def row(**kw):
    base=dict(refund_id="R1",order_id="O1",customer_name="Test",phone="01711000001",
        reason="damaged_item",requested_at="2026-12-20",promised_by="",paid_amount="1000",
        amount_due="1000",amount_refunded="0",paid_channel="bkash",refund_channel="bkash",
        status="pending",refunded_at="",refund_trx="",reject_reason="")
    base.update(kw); return base
def one(**kw): return audit([row(**kw)],now=NOW)["refunds"][0]
def test_overdue(): assert one(requested_at="2026-12-01")["verdict"]=="OVERDUE"
def test_on_track(): assert one()["verdict"]=="ON_TRACK"
def test_due_soon(): assert one(requested_at="2026-12-14")["verdict"]=="DUE_SOON"
def test_fast_reason_window(): assert one(reason="unable_to_supply",requested_at="2026-12-19")["verdict"]=="OVERDUE"
def test_promised_by_wins(): assert one(requested_at="2026-12-01",promised_by="2026-12-30")["verdict"]=="ON_TRACK"
def test_paid_on_time(): assert one(status="completed",amount_refunded="1000",refunded_at="2026-12-22",refund_trx="TX1")["verdict"]=="PAID_ON_TIME"
def test_paid_late(): assert one(requested_at="2026-12-01",status="completed",amount_refunded="1000",refunded_at="2026-12-20",refund_trx="TX1")["verdict"]=="PAID_LATE"
def test_partial(): r=one(status="completed",amount_refunded="400",refund_trx="TX1"); assert r["verdict"]=="PARTIAL" and r["balance_due"]==600
def test_channel_mismatch(): assert one(status="completed",amount_refunded="1000",refund_channel="nagad",refund_trx="TX1")["verdict"]=="CHANNEL_MISMATCH"
def test_missing_trx(): assert one(status="completed",amount_refunded="1000")["verdict"]=="MISSING_TRX"
def test_cash_needs_no_trx(): assert one(status="completed",amount_refunded="1000",paid_channel="cash",refund_channel="cash")["verdict"]=="PAID_ON_TIME"
def test_duplicate_trx():
    rep=audit([row(refund_id="A",status="completed",amount_refunded="1000",refund_trx="TX9"),
               row(refund_id="B",status="completed",amount_refunded="1000",refund_trx="tx9")],now=NOW)
    assert all(r["verdict"]=="DUPLICATE_TRX" for r in rep["refunds"])
def test_amount_exceeds_paid(): assert one(amount_due="1500")["verdict"]=="AMOUNT_EXCEEDS_PAID"
def test_rejected_without_reason(): r=one(status="rejected"); assert r["verdict"]=="REJECTED" and "rejected_without_reason" in r["issues"]
def test_needs_info(): assert one(requested_at="")["verdict"]=="NEEDS_INFO"
def test_mask_phone(): assert mask_phone("01711000001")=="0171***001"
def test_bangla_digits_amount(): assert one(amount_due="১০০০",paid_amount="১০০০")["amount_due"]==1000
def test_summary_and_render():
    rep=audit(load_csv(open("examples/refunds.csv",encoding="utf-8").read()),now=NOW)
    assert rep["summary"]["total"]==5 and rep["summary"]["overdue_amount"]==1250
    assert "OVERDUE" in render_text(rep) and "রিফান্ড" in render_text(rep,"bn")
    assert "refund_id" in render_csv(rep)
def test_drafts_masked():
    r=one(); assert "01711000001" not in r["draft_en"] and "রিফান্ড" in r["draft_bn"]
