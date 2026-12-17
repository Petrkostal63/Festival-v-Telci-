# Rozpoznávání hracích karet – výzkumný prototyp

Offline rozpoznávání karet ze **statických obrázků** (syntetická data).

| Modul | Obsah |
|---|---|
| `cardvision/db.py` | A – databáze 52 karet (id, hodnota, symbol, barva, metadata rohů) |
| `cardvision/render.py` | referenční obrázky karet, testovací scény, JPEG komprese, odlesk |
| `cardvision/recognizer.py` | B+C – detekce (OpenCV kontury + minAreaRect), perspektivní narovnání, template matching rohu (hodnota, symbol), kontrola barvy, skóre jistoty, souřadnice |
| `cardvision/consistency.py` | D – duplicity, soulad s databází, nízká jistota → `needs_confirmation` |
| `cardvision/stats.py` | E – obecná kombinatorika (zbývající karty, pravděpodobnosti, hypergeometrické rozdělení) |
| `tests/` | F – každá z 52 karet, více karet, rotace, měřítko, JPEG, odlesk, zakrytý roh, duplicity, přesnost a rychlost |

```
pip install opencv-python-headless numpy pillow pytest
python -m pytest -q -s tests
```

## Omezení
- Šablony se generují ze stejného rendereru jako testy: výsledky platí pro syntetická data, ne pro fotky.
- Překrývající se karty se spojí v jeden obrys a nerozpoznají se. Dalším krokem by byla segmentace (watershed / CNN).
- OCR je řešené template matchingem glyfů; CNN klasifikátor není zahrnutý.
- Záměrně chybí snímání obrazovky, sledování videa v reálném čase a herní rady.
