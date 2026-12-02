# M42: the drawing teaches the checker (plan, written before any run)

Written 29 November 2026, before any vision model has been asked about these symbols and before any key exists.
**What I had seen when writing it:** small overviews of all pages of the San Jose set (the legend sheet among them), the output
of the app's automatic legend reader on it, and the seven symbol pictures it cut out.

## The idea

Every drawing set has its own symbol language, and says it in its legend. A model asked for a "smoke detector" has to guess
how this architect draws one. Shown the set's own legend symbol, it only has to find the same shape. That needs no training,
no labels and no list of symbol styles, and it follows whatever set is uploaded.

I tried finding legend symbols before by their exact strokes, by picture correlation and by shape distance; all failed on a
real set ([M32](M32_part_by_part_and_vision.md)). A vision model given the symbol as an example has not been tried here.
Published work tests this way of asking on other engineering drawings (one example shown at the time of the question:
BlueprintSymVL, Results in Engineering 28, 2025), and reports that current models are not reliable enough to work unchecked.

## What is frozen

* **The symbols:** cut out by the app's legend reader and `scripts/legend_exemplars.py`, with no hand choosing. On the San Jose
  set it keeps seven: recessed light, smoke and carbon monoxide detector, hanging light, bathroom fan, light switch, outlet,
  ground fault outlet. Some pictures include a few strokes of a neighbouring row; they are used as cut.
* Finding these needed one fix to the legend reader, made today: a drawn shape now belongs to the legend row whose words are
  nearest, so neighbouring symbols are no longer cut together. It was made by looking at the cut pictures, not at any answer.
* **Model:** `Qwen/Qwen3-VL-32B-Instruct`, temperature 0.
* **Two ways of asking**, every one of the 400 tiles of the set about every symbol, so no search is involved:
  * *name:* the tile, and "is this visible: the symbol for: <the legend's words>";
  * *legend:* the legend's symbol picture, then the tile, and "is that symbol drawn in the second picture, other than in a
    legend".
* The wording is in `scripts/find_verify_cluster.py` as committed with this page.

## The key

An AI assistant marks, for each symbol, the tiles that hold at least one such symbol drawn on a drawing. Tiles that touch the
legend itself are left out. A tile where it cannot be told is left out for that symbol. **The key is committed before any
result is brought back from the cluster** (see the change of order below). Nobody else checks it.

## Pass marks, decided now

Counted over all pairs of symbol and tile, for symbols with at least one right tile:

| | Mark |
| --- | --- |
| A. The legend way is better than the name way | F1 at least **10 points** higher |
| B. It finds the symbols | recall at least **60%** |
| C. What it says is there, is there | precision at least **50%** |

With fewer than 20 right pairs in all, the result is **inconclusive**. Precision and recall of both ways are reported per symbol.

* **If all are met:** the next step is another set's legend, not the app. One set cannot show that this works in general.
* **If any is missed:** this page records it, with the symbols that failed.

## What this cannot show

One legend of one set. The symbols are electrical and lighting ones. A pass would say the idea is worth testing widely, not
that it works on any drawing.

## Results (added 30 November, after the run)

Every one of the 400 tiles of the San Jose set was asked about each of the seven legend symbols, in both ways
(`Qwen/Qwen3-VL-32B-Instruct`). 31 pairs of symbol and tile are right.

| | Name | Legend picture |
| --- | --- | --- |
| Precision | 35% | **53%** |
| Recall | 29% | **77%** |
| F1 | 0.32 | **0.63** |

| Mark | Needed | Got | |
| --- | --- | --- | --- |
| A. F1 higher with the legend picture | at least 10 points | 32 points | met |
| B. Recall with the legend picture | at least 60% | 77% | met |
| C. Precision with the legend picture | at least 50% | 53% | met, narrowly |

**All three marks are met.** Showing the set's own symbol doubled the F1, with no training and no labels: the symbols were cut
from the legend by the app. By symbol (found of right; wrong yes): switch 8 of 8 (2), ground fault outlet 6 of 8 (3), recessed
light 3 of 4 (5), smoke detector 2 of 2 (3; by name 0 of 2), hanging light 2 of 2 (3), bathroom fan 2 of 2 (5), **plain outlet 1
of 5** (0). The plain and the ground fault outlet differ only by a small label.

**What it does not show.** **One legend of one set.** Nearly half of its yes answers are wrong, so it is a way of pointing, not
of counting. The plan's next step is another set's legend, not the app.
