# The Story in the Picture

Can an open vision-language model read a biblical painting the way an art historian does: not only which story, but what the painter says about it? A research capstone project, Information Systems Engineering, Ben-Gurion University of the Negev, 2026 to 2027.

Team: Matan Noam, Or Cohen. Supervisors: Prof. Mark Last, Dr. Armin Shmilovici.

## Idea

Biblical paintings are commentary, not illustration. Jo Milgrom calls this "visual midrash": composition, color, symbols and spatial relations are a narrative language. A prior student project (Alper) showed that a vision-language model can decode that language on 46 paintings of Bathsheba and of Sarah and Hagar, using closed models and no held-out test set.

We extend that idea into a reproducible study. We take an open vision-language model served with vLLM on a university GPU and give it, in context only, what an art historian has: an iconographic glossary, knowledge about each story, expert readings, and a fixed reading protocol that combines Panofsky's three levels with Alper's four narrative models. No fine-tuning.

Two stages. Stage 1: for every painting, the model tells the story behind it, and we check it against the biblical text and an answer key, across six teaching conditions including a control. Stage 2: for every story with ten or more painters, we compare the readings to find shared and differing motifs, and test them against expert commentary (Sefaria "Art as Midrash") and the painter's period, style and background.

## Repository

- `data/` benchmark paintings per story, metadata, answer keys
- `knowledge/` glossary, story knowledge, annotated examples, prompts and reading protocol
- `src/` collection, validation, prompt conditions, retrieval, experiment runner, evaluation
- `results/` raw outputs, tables, figures
- `docs/` submitted documents and presentations



## Status

Semester A, chapter 1: research direction set with the supervisors on 4.11.2026, first presentation on 12.11, compute access being arranged, first demo in preparation.
