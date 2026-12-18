# The knowledge in the context

| Folder | Condition | What |
|---|---|---|
| `glossary/glossary.md` | C1, C4 | terms for reading a painting, the same for every story (K1) |
| `stories/<story>.md` | C2, C4 | one page per story: the text by verse, figures, objects, usual moments, open questions, look-alike scenes (K2). Names no painting and no painter |
| `examples/<work id>.json` | C3, C4 | two annotated readings per story (30), from the learning set only (K3). Status: draft, to be checked by the team |
| `prompts/` | all | `system.md` and `question-open.md` / `question-closed.md` for every condition, `protocol.md` for C4 only |
| `rubric/judge.md` | judge | the frozen level 1 to 3 rubric of section 9.2, as the judge prompt (E2) |
| `control/control.md` | CTRL | text with no link to art or the Bible, cut to the length of the C4 knowledge (K5) |

Rules: nothing here may discuss a test work (`python src/validate/leak.py` checks painter names). The prompts and
this folder are frozen in git before the main run (K6).

Open: Alper's four prompts (the zip never arrived); the protocol uses our reading of his four narrative models.
Source notes on the story pages to spot-check: Rashi on Genesis 21:9 and 28:12, Genesis Rabbah 15 and 22,
Sotah 9b, 12b and 37a, Shabbat 89a, Josephus Antiquities 1.4, Augustine City of God 16.4 and 16.32.
