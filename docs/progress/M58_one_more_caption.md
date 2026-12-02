# M58: one more caption must not hide a drawing

Written 1 December 2026. This fault was found while building the five sheet demonstration. It is a repair with a measurement
before and after, **not a test planned in advance**.

## The fault

I added a line naming each sheet in a corner ("VILLA 5, FEUILLE A-105, INDICE A"). One sheet then gave no rooms at all and
was no longer read as a floor plan; three others lost a room each. Words such as "feuille", "projet" or "indice" mark title
block text, and the reader drew **one box around all such words** and left everything inside it out of the wall search. With
a title block on the right and a caption on the left, that box covered the drawing. Real sheets often carry such words in
more than one place.

## The repair

`annotate/layout.py` now makes one box for each group of title block words that lie together (within three character
heights), and each box is left out on its own. The sheet's title block is the group with the most words. Tests:
`tests/unit/test_title_block_boxes.py`.

## Measured

`python scripts/caption_eval.py`: each of the 25 kinds of planted error on its own made up plan (seed 12), as made and with
a line of title block words added in the lower left corner. The first run used the code before the repair.

| | Before | After |
| --- | --- | --- |
| Expected findings raised on the plans as made | 36 of 36 | 36 of 36 |
| Expected findings raised with the caption added | **30 of 36** | **36 of 36** |
| Plans whose findings the caption changes, of 25 | **8** | **0** |

## What this does not show

One caption in one corner on plans from this project's generator. A title block word standing in the middle of a drawing
still leaves a small box around itself out of the wall search. Real drawing sets were not measured.
