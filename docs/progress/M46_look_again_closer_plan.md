# M46: look again, closer (plan, written before any run)

Written 29 November 2026, before any answer of any model on the new sets has been seen. The job of
[M41](M41_find_then_verify_plan.md) is waiting in the queue.

## The idea

A tile of a large sheet shows a switch or an outlet only a few pixels wide. The checking model's "yes" comes with a box: the
place it thinks it saw the thing. The drawings are vector files, so that place can be **drawn again from the file, larger**, with
no loss, and the same question asked about the close view. A yes that does not survive the closer look is dropped. A reviewer
does the same: sees something, zooms in. Zooming and cropping to help vision models is established; using a vector drawing's own
redraw as a second, independent look at a claimed place has not been measured here.

## What is frozen

* After M41's job: for every tile among the search's first 10 where the model said yes **and** gave a box, the close view is the
  box made **3 times** as wide and as high, never less than a quarter of the tile's side, kept inside the page, drawn from the
  PDF with the longer side 1344 pixels.
* The same model and the same question as M41 are asked about the close view.
* **Shown:** the first 3 tiles, in the search's order, whose first answer **and** close answer are yes. A yes without a usable
  box is not confirmed.
* The script is `scripts/zoom_cluster.py` as committed with this page.

## Pass marks, decided now

Against M41's own figures on the same queries, all three:

| | Mark |
| --- | --- |
| A. Shown tiles that are right | at least **10 points** higher than M41 |
| B. A right tile is shown (drawn only) | at most **10 points** lower than M41 |
| C. Nothing shown for absent objects | not lower than M41 |

## What this cannot show

The same sets and key as M41. It depends on the first box being near the thing: a thing seen in the wrong place cannot be
confirmed there, even if it is elsewhere in the tile.

## Status

1 December: **no result.** The job ran on the cluster and failed after 6 minutes: the model server did not start. The close views
had been prepared, but no question was asked, so none of the three marks is judged. This is neither a pass nor a miss.

The server log reports that no temporary file could be created in `/tmp` (input/output error), and a compile step of the server
then stopped. A fault of that compute node is the likely cause, not confirmed. Pointing `TMPDIR` to another folder is a possible
fix, not tried: on 1 December the cluster estimated that a new job would start on 12 December, after our deadline.
