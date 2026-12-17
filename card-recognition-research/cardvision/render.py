"""Generátor referenčních obrázků karet a testovacích scén."""
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from .db import CARD_DB

W, H = 250, 350
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
RANK_BOX = (6, 4, 56, 50)     # x0,y0,x1,y1 v normalizované kartě
SUIT_BOX = (6, 50, 56, 92)
RED, BLACK = (200, 20, 30), (15, 15, 15)


def _f(size):
    return ImageFont.truetype(FONT, size)


def _centered(draw, box, text, font, fill):
    x0, y0, x1, y1 = box
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    draw.text((x0 + (x1 - x0 - (r - l)) / 2 - l, y0 + (y1 - y0 - (b - t)) / 2 - t), text, font=font, fill=fill)


def render_card(cid):
    c = CARD_DB[cid]
    col = RED if c["color"] == "red" else BLACK
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=14, fill=(250, 250, 250))
    half = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(half)
    _centered(hd, RANK_BOX, c["rank"], _f(32 if c["rank"] == "10" else 38), col)
    _centered(hd, SUIT_BOX, c["symbol"], _f(36), col)
    img.paste(half, (0, 0), half)
    rot = half.rotate(180)
    img.paste(rot, (0, 0), rot)
    big = c["rank"] if c["kind"] == "face" else c["symbol"]
    _centered(d, (40, 90, 210, 260), big, _f(110), col)
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def scene(cards, canvas=(900, 1400), bg=(45, 95, 55)):
    """cards: list of (cid, (cx, cy), angle_deg, scale). Vrací BGR obraz a ground truth."""
    img = np.full((canvas[0], canvas[1], 3), bg, np.uint8)
    truth = []
    for cid, (cx, cy), ang, sc in cards:
        card = render_card(cid)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), ang, sc)
        M[0, 2] += cx - W / 2
        M[1, 2] += cy - H / 2
        warped = cv2.warpAffine(card, M, (canvas[1], canvas[0]))
        mask = cv2.warpAffine(np.full((H, W), 255, np.uint8), M, (canvas[1], canvas[0]))
        cardmask = cv2.warpAffine((card.sum(2) > 0).astype(np.uint8) * 255, M, (canvas[1], canvas[0]))
        m = (mask > 127) & (cardmask > 127)
        img[m] = warped[m]
        truth.append({"id": cid, "center": (cx, cy)})
    return img, truth


def jpeg(img, q):
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, q])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def glare(img, center, axes, strength=0.6):
    over = img.copy()
    cv2.ellipse(over, center, axes, 0, 0, 360, (255, 255, 255), -1)
    over = cv2.GaussianBlur(over, (0, 0), 15)
    return cv2.addWeighted(img, 1 - strength, over, strength, 0)
