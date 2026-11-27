# The World in One Page — 26 November 2026

[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/kurage-0108/news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/kurage-0108/news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

An entry for the make.fun competition **news-image-20261126**: a single
1024×1024 newspaper-style front page that sums up the world news of
**Thursday 26 November 2026**.

![The World in One Page — 26 November 2026](entry.png)

## On the page

- Masthead and a date band: THURSDAY 26 NOVEMBER 2026.
- Three lead stories: a drone attack in Kuwait kills two Italian technicians
  (Iran denies a role); Spain's Pablo Hernández de Cos is picked to lead the
  ECB; Japan, China, Brazil and India push back at the US "overcapacity"
  tariff plan.
- 27 numbered briefs grouped by region (Middle East, Europe, Asia-Pacific,
  Americas, Africa) and 6 sport items: 36 stories in all.
- A world map and a Europe / Middle East / North Africa inset whose numbered
  pins match the story numbers (29 stories have a place on the map).
- An "In numbers" ticker and a footer naming the sources.

## How it is made

Everything is standard-library Python (3.12 and 3.13), with no network access
and no external assets:

| File | Role |
| --- | --- |
| `main.py` | Entrypoint. Renders `$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`); if drawing ever fails it copies the bundled `entry.png` instead. |
| `src/build_image.py` | Page layout: masthead, leads, maps and pins, balanced brief columns, ticker, footer. |
| `src/strokefont.py`, `src/glyphs.py` | A monoline vector font drawn for this entry, rendered as cached anti-aliased glyph masks with word wrapping. |
| `src/worldmap.py` | Hand-written coarse coastlines (longitude/latitude) and an equirectangular view. |
| `src/raster.py` | RGB canvas, anti-aliased shapes and polygon filling, and a minimal PNG encoder. |
| `src/news.json` | Every headline, summary, coordinate and number, written for this page. |

Run it locally:

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

The output is deterministic (no clock, no randomness, no hash-ordered
iteration): two runs write byte-identical PNGs.

## License

MIT, see [LICENSE](LICENSE).
