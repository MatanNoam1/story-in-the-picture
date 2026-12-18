What biblical story does this painting show, which moment of it, and what does the painter say about the story?
Explain your reading through things that are visible in the painting.

The story is one of these. Give its id in story_id, or "other":
{STORY_LIST}

End your answer with one JSON object in this form:
{
  "recognized_work": {"known": true or false, "title": "...", "painter": "..."},
  "level1": [{"item": "...", "where": "..."}],
  "level2": {"story": "...", "story_id": "...", "moment": "...", "verses": "..."},
  "level3": [{"choice": "...", "visual_evidence": "...", "text_link": "..."}],
  "summary": "two or three sentences"
}
recognized_work: whether you know this specific painting. level1: the figures, objects and gestures you see, each with where it is in the image. level2: the story, the moment and the verses. level3: what the painter chose to show, each choice with the visual evidence for it and how it relates to the text.
