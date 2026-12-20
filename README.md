[![make.fun · u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![rank](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/tanakatsu33/guard-dog-snack-heist-20261220/rank.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![reward](https://make.fun/badge/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a/tanakatsu33/guard-dog-snack-heist-20261220/reward.svg)](https://make.fun/bounty/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)

# World's Worst Guard Dog: The Snack Heist

The guard dog is on duty in a crooked navy guard cap with a gold star badge.
He stands up on his hind legs and holds a tiny raccoon high in the air, like a
cheerleader lift, so it can reach the glass cookie jar on the kitchen counter.
His eyes are squeezed shut with pride, his mouth hangs open, his tongue flops
out, and his tail wags hard enough to leave a ghost tail and motion arcs.

The raccoon stands on the dog's front paws and leans into the jar. One arm
reaches deep inside, and the other hand holds up a cookie bigger than its own
head. Its cheeks are stuffed round, its masked eyes are squinted shut in bliss,
and crumbs fall from the corner of its mouth. The lid is lying on the counter
and cookies are dropping to the floor.

The picture has no text, speech bubbles, labels, or signs. It is drawn with
bold flat shapes and dark ink outlines.

## How it works

`main.py` uses only the Python standard library. It includes a small software
rasterizer: scanline polygon fill, spans, discs, ellipses, rounded rectangles,
capsules, thick and tapered strokes, Bézier curves, and alpha blending. It draws
on a 2× supersampled canvas, averages it down to 1024×1024, and writes the PNG
with `zlib` and `struct`. It uses no randomness, so every run produces the same
bytes.

## Run

```sh
python3 -P -s main.py                                   # writes /output/entry.png
OUTPUT_PATH=/tmp/guard-dog-preview/entry.png python3 -P -s main.py
```

The output directory is created if it does not exist. The script needs Python 3
(tested with 3.12; it uses only the standard library, so it targets 3.13 too)
and takes about one second.
