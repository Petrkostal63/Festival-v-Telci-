"""A. Knihovna 52 karet + metadata pro rozpoznávání."""
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
SUITS = {
    "S": {"name": "spades", "symbol": "\u2660", "color": "black"},
    "H": {"name": "hearts", "symbol": "\u2665", "color": "red"},
    "D": {"name": "diamonds", "symbol": "\u2666", "color": "red"},
    "C": {"name": "clubs", "symbol": "\u2663", "color": "black"},
}
VALUES = {r: i + 2 for i, r in enumerate(RANKS)}  # 2..14 (A=14)


def build_db():
    db = {}
    for s, meta in SUITS.items():
        for r in RANKS:
            cid = f"{r}{s}"
            db[cid] = {
                "id": cid,
                "rank": r,
                "value": VALUES[r],
                "kind": "face" if r in "JQKA" else "number",
                "suit": s,
                "suit_name": meta["name"],
                "symbol": meta["symbol"],
                "color": meta["color"],
                "label": f"{r}{meta['symbol']}",
                "recognition": {"corner_rank": r, "corner_suit": meta["symbol"],
                                 "corners": ["top_left", "bottom_right_rot180"]},
            }
    return db


CARD_DB = build_db()
