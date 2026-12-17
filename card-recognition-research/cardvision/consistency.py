"""D. Kontrola konzistence výsledků."""
from collections import defaultdict
from .db import CARD_DB

THRESHOLD = 0.6


def check(result, threshold=THRESHOLD):
    issues, by_id = [], defaultdict(list)
    for o in result["objects"]:
        if o["card_id"] not in CARD_DB:
            issues.append({"type": "unknown_card", "object_id": o["object_id"]})
        if o["confidence"] < threshold:
            issues.append({"type": "low_confidence", "object_id": o["object_id"], "card_id": o["card_id"]})
        by_id[o["card_id"]].append(o["object_id"])
    for cid, ids in by_id.items():
        if len(ids) > 1:  # jeden balíček => každá karta max. jednou
            issues.append({"type": "duplicate", "card_id": cid, "object_ids": ids})
    return {"ok": not issues, "needs_confirmation": bool(issues), "issues": issues}
