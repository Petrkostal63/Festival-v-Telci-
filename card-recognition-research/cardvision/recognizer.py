"""B+C. Detekce karet (OpenCV kontury), normalizace perspektivy,
klasifikace rohových symbolů template matchingem (šablonové "OCR") + kontrola barvy."""
import time
import numpy as np
import cv2
from .db import CARD_DB, RANKS, SUITS
from .render import render_card, W, H, RANK_BOX, SUIT_BOX

GLYPH = (32, 40)


def _glyph(crop):
    g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    pts = cv2.findNonZero(b)
    if pts is None or b.mean() < 2:
        return None
    x, y, w, h = cv2.boundingRect(pts)
    b = b[y:y + h, x:x + w]
    s = max(w, h)
    pad = np.zeros((s, s), np.uint8)
    pad[(s - h) // 2:(s - h) // 2 + h, (s - w) // 2:(s - w) // 2 + w] = b
    return cv2.resize(pad, GLYPH, interpolation=cv2.INTER_AREA).astype(np.float32)


def _crop(img, box):
    x0, y0, x1, y1 = box
    return img[y0:y1, x0:x1]


def _build_templates():
    rank_t, suit_t = {}, {}
    for r in RANKS:
        rank_t[r] = _glyph(_crop(render_card(r + "S"), RANK_BOX))
    for s in SUITS:
        suit_t[s] = _glyph(_crop(render_card("A" + s), SUIT_BOX))
    return rank_t, suit_t


RANK_T, SUIT_T = _build_templates()


def _match(g, templates):
    if g is None:
        return None, 0.0, None
    scores = {k: float(cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED)[0, 0]) for k, t in templates.items()}
    best = sorted(scores.items(), key=lambda kv: -kv[1])
    margin = best[0][1] - best[1][1]
    return best[0][0], best[0][1], margin


def _is_red(crop):
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    ink = hsv[..., 2] < 200
    ink |= hsv[..., 1] > 80
    if ink.sum() < 5:
        return None
    red = ((hsv[..., 0] < 10) | (hsv[..., 0] > 170)) & (hsv[..., 1] > 80)
    return red[ink].mean() > 0.3


def _order_box(box):
    """Seřadí 4 body tak, aby kratší hrana byla nahoře (karta na výšku)."""
    box = box[np.argsort(np.arctan2(box[:, 1] - box[:, 1].mean(), box[:, 0] - box[:, 0].mean()))]
    # nyní v pořadí kolem středu; zajisti, že hrana 0-1 je kratší
    if np.linalg.norm(box[0] - box[1]) > np.linalg.norm(box[1] - box[2]):
        box = np.roll(box, -1, axis=0)
    return box.astype(np.float32)


def detect_cards(img, min_area_frac=0.002):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = ((hsv[..., 1] < 60) & (hsv[..., 2] > 150)).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cnts:
        if cv2.contourArea(c) < min_area_frac * img.shape[0] * img.shape[1]:
            continue
        rect = cv2.minAreaRect(c)  # robustní vůči částečnému zakrytí uvnitř obrysu
        (w, h) = rect[1]
        ar = max(w, h) / max(1, min(w, h))
        if not 1.15 < ar < 1.8:
            continue
        out.append({"rect": rect, "box": _order_box(cv2.boxPoints(rect))})
    return out


def warp(img, box):
    dst = np.float32([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]])
    return cv2.warpPerspective(img, cv2.getPerspectiveTransform(box, dst), (W, H))


def classify_card(card):
    """Zkusí oba rohy (levý horní a pravý dolní otočený o 180°), vybere jistější."""
    best = None
    for corner, im in (("top_left", card), ("bottom_right", cv2.rotate(card, cv2.ROTATE_180))):
        r, rs, rm = _match(_glyph(_crop(im, RANK_BOX)), RANK_T)
        s, ss, sm = _match(_glyph(_crop(im, SUIT_BOX)), SUIT_T)
        if r is None or s is None:
            continue
        red = _is_red(_crop(im, SUIT_BOX))
        color_ok = red is None or red == (SUITS[s]["color"] == "red")
        conf = max(0.0, min(rs, ss)) * (1.0 if color_ok else 0.5) * min(1.0, 0.5 + 2 * min(rm, sm))
        cand = {"rank": r, "suit": s, "confidence": round(conf, 3), "corner": corner,
                "rank_score": round(rs, 3), "suit_score": round(ss, 3), "color_ok": color_ok}
        if best is None or cand["confidence"] > best["confidence"]:
            best = cand
    return best


def recognize(img):
    t0 = time.perf_counter()
    results = []
    for i, det in enumerate(detect_cards(img)):
        cls = classify_card(warp(img, det["box"]))
        if cls is None:
            continue
        cid = cls["rank"] + cls["suit"]
        results.append({
            "object_id": i,
            "card_id": cid,
            "rank": cls["rank"],
            "suit": cls["suit"],
            "symbol": CARD_DB[cid]["symbol"],
            "confidence": cls["confidence"],
            "center": tuple(round(v, 1) for v in det["rect"][0]),
            "box": det["box"].round(1).tolist(),
            "angle": round(det["rect"][2], 1),
            "details": cls,
        })
    return {"objects": results, "ms": round((time.perf_counter() - t0) * 1000, 1)}
