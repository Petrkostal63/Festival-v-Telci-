import time
import numpy as np
import pytest
from cardvision.db import CARD_DB
from cardvision.render import scene, jpeg, glare, render_card
from cardvision.recognizer import recognize
from cardvision.consistency import check
from cardvision.stats import draw_probabilities, hypergeom_at_least

IDS = list(CARD_DB)


def ids_of(res):
    return sorted(o["card_id"] for o in res["objects"])


def test_db_complete():
    assert len(CARD_DB) == 52
    assert {c["value"] for c in CARD_DB.values()} == set(range(2, 15))


@pytest.mark.parametrize("cid", IDS)
def test_each_card(cid):
    img, _ = scene([(cid, (300, 300), 0, 1.0)], canvas=(600, 600))
    res = recognize(img)
    assert ids_of(res) == [cid]
    assert check(res)["ok"]


@pytest.mark.parametrize("angle", [0, 17, 90, 180, 245])
def test_multi_rotated(angle):
    cards = ["AS", "10H", "QD", "7C", "2H"]
    img, _ = scene([(c, (160 + i * 270, 450), angle + i * 11, 0.6) for i, c in enumerate(cards)])
    assert ids_of(recognize(img)) == sorted(cards)


@pytest.mark.parametrize("scale", [0.45, 0.7, 1.0, 1.6])
def test_scale(scale):
    cards = ["KS", "9D", "3C"]
    img, _ = scene([(c, (250 + i * 450, 450), 5, scale) for i, c in enumerate(cards)])
    assert ids_of(recognize(img)) == sorted(cards)


@pytest.mark.parametrize("q", [20, 40, 70])
def test_jpeg(q):
    cards = ["JH", "6S", "8D"]
    img, _ = scene([(c, (250 + i * 450, 450), -8, 0.8) for i, c in enumerate(cards)])
    assert ids_of(recognize(jpeg(img, q))) == sorted(cards)


def test_glare():
    img, _ = scene([("4H", (400, 450), 0, 1.0), ("AC", (900, 450), 0, 1.0)])
    img = glare(img, (400, 450), (60, 90), 0.5)
    assert ids_of(recognize(img)) == ["4H", "AC"]


def test_partial_occlusion_one_corner():
    img, _ = scene([("5D", (500, 450), 0, 1.0)])
    img[275:380, 375:470] = (60, 60, 60)  # zakrytý levý horní roh
    res = recognize(img)
    assert ids_of(res) == ["5D"]
    assert res["objects"][0]["details"]["corner"] == "bottom_right"


def test_duplicate_flagged():
    img, _ = scene([("AS", (300, 450), 0, 1.0), ("AS", (900, 450), 0, 1.0)])
    rep = check(recognize(img))
    assert rep["needs_confirmation"] and rep["issues"][0]["type"] == "duplicate"


def test_low_confidence_requests_confirmation():
    img, _ = scene([("9S", (500, 450), 0, 1.0)])
    img[275:380, 375:470] = (60, 60, 60)
    img[520:625, 530:625] = (60, 60, 60)  # oba rohy zakryté
    rep = check(recognize(img))
    assert rep["needs_confirmation"] or not recognize(img)["objects"]


def test_accuracy_and_speed_report():
    rng = np.random.default_rng(0)
    correct = total = 0
    times = []
    for _ in range(20):
        cs = list(rng.choice(IDS, 4, replace=False))
        img, _ = scene([(c, (200 + i * 330, 450), float(rng.uniform(0, 360)), float(rng.uniform(0.5, 0.75)))
                        for i, c in enumerate(cs)])
        img = jpeg(img, int(rng.integers(30, 90)))
        res = recognize(img)
        times.append(res["ms"])
        got = ids_of(res)
        correct += len(set(got) & set(cs))
        total += len(cs)
    acc = correct / total
    print(f"\npřesnost={acc:.3f}  medián={np.median(times):.1f} ms/snímek")
    assert acc >= 0.97


def test_stats():
    p = draw_probabilities(["AS", "AH"])
    assert p["remaining"] == 50 and abs(p["rank"]["A"] - 2 / 50) < 1e-9
    assert abs(hypergeom_at_least(52, 4, 5, 1) - (1 - 0.6588419)) < 1e-6
