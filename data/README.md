# The corpus

One CSV per story in `data/benchmark/`. One row per work. The images are in `data/raw/<story>/`
and are not tracked in git (run the two scripts to get them again).

## How it is built

```
python src/collect/wikidata.py <story>    # list the candidates  -> data/candidates/<story>.json
python src/collect/commons.py <story>     # check, download, write -> data/benchmark/<story>.csv
```

1. `data/stories.json` defines each story: its Iconclass code and the verses for each moment.
2. `wikidata.py` asks Wikidata for every work with that Iconclass code and an image. It keeps one
   work per painter (the best known one) and orders the list so that all periods are covered.
3. `data/candidates/<story>.manual.json` holds works added by hand: the works of the Alper paper
   and works Wikidata misses. They are put first. Rules for adding works: `data/candidates/BRIEF.md`.
4. `commons.py` checks every image on Wikimedia Commons (exists, license, size), downloads it,
   and writes the CSV. It takes the first 25 works of the automatic list with a width of 960 px or
   more, and all the works added by hand. The rest of the list stays in the candidates file as a reserve
   (for example for the knowledge base examples, which must not be in the benchmark).
5. `data/raw/<story>/_contact.jpg` is a sheet of thumbnails for a check by eye.
   A work that fails the check goes into `exclude` in `data/stories.json`, with the reason.

## Where each field comes from

| Field | Source |
|---|---|
| painting_title, painter, year, country, museum | Wikidata (or the Commons page, for works added by hand) |
| period | fixed year bands: before 1400 Medieval, to 1599 Renaissance, to 1749 Baroque, to 1799 18th century, to 1899 19th century, then Modern |
| style | Wikidata "movement" of the work or the painter. Empty if Wikidata has none |
| verses, moment | the Iconclass code of the work: its English text is the moment, `data/stories.json` maps it to verses |
| fame | number of Wikipedia articles about the work: 5 or more famous, 1 to 4 known, 0 obscure |
| painter_background, background_basis | Wikidata "religion" of the painter. If missing: `data/painters.json`, tagged from art-history knowledge, with a basis line and a confidence |
| in_alper | true if the work is in the appendix of the Alper paper |
| found_by | wikidata or manual |
| in_sefaria | link to the Sefaria "Art as Midrash" sheet that discusses the work, else empty. Works of the automatic list are marked through `data/sefaria.json` |
| license, commons_artist, commons_date, width, height, sha1 | Wikimedia Commons API |
| flags | problems found by the script, see below |

## Flags

- `no_image`: the work is still in copyright (mostly 20th century Jewish and Israeli painters from the Alper list). It is listed, without an image.
- `check_license`: the Commons license is not public domain. The image was not downloaded.
- `check_painter`: the painter name is not on the Commons page. Check the attribution.
- `small_image`: narrower than 800 px.
- `grayscale`: a print, a drawing, or an old black and white photo of a painting.
- `same_file_as_...`, `title_not_found`.

## Open before the tags are used in an analysis

- A work with `in_sefaria` has an expert reading on its sheet. That reading is the answer key for stage 2,
  so the sheet text about a benchmark work must not go into the knowledge base.
- Sefaria sheets checked so far (first five stories only): Binding of Isaac (498544), Joseph (496683), David (499012), Abraham's trials (498022).
  Sculpture and textiles on the sheets were left out. Works that are in copyright or not on Commons are listed without an image.
- `painter_background` also has the values `muslim` and `orthodox`.

- `painter_background` tags from `data/painters.json` were not checked by a person. Low confidence tags are marked in `background_basis`.
- `fame` is a proxy. It measures how known the painting is on Wikipedia, not how often a model saw it.
- Works with no Iconclass code on Wikidata are missed by the automatic list. Jewish painters and the 19th and 20th century are thin.
- In the ten stories added on 14.11 the verses are those of the whole story, not of the moment shown.
