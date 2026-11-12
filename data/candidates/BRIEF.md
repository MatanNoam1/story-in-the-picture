# Brief: candidate paintings for one Bible story

Goal: a list of paintings of ONE Hebrew Bible story, by as many DIFFERENT painters as possible
(target 18 to 25 works, at least 15 distinct painters), each with a verified image on Wikimedia Commons.

How to search (use curl with -A "corpus-collector/0.1", no personal details):
- Commons categories: https://commons.wikimedia.org/w/api.php?action=query&list=categorymembers&cmtitle=Category:<name>&cmlimit=500&cmtype=file|subcat&format=json
- Commons search: https://commons.wikimedia.org/w/api.php?action=query&list=search&srnamespace=6&srlimit=50&srsearch=<query>&format=json
- Verify EVERY title: https://commons.wikimedia.org/w/api.php?action=query&titles=<File:...>&prop=imageinfo&iiprop=url|size|extmetadata&format=json
  (URL-encode titles. A title counts only if imageinfo comes back.)

Rules:
- Paintings, frescoes, prints, manuscript illuminations. No photos of sculpture, no stained glass, no book covers, no modern fan art.
- Prefer one work per painter. A second work by the same painter only if it is a clearly different composition.
- Spread over periods (medieval to early 20th century), countries, and painter backgrounds
  (Catholic, Protestant, Jewish, secular). Jewish painters with public-domain work are especially wanted
  (for example Maurycy Gottlieb, Moritz Oppenheim, E. M. Lilien, Jozef Israels, Lesser Ury) if they painted the story.
- Image should be a good reproduction: width at least 800 px, the whole painting, not a detail, not a frame photo at an angle.
- License must be public domain / CC0 / PD-Art. If a work is still in copyright (painter died after 1955), list it with commons_title null.
- Never invent a title, painter, year or museum. Unknown stays "unknown". Take facts from the Commons file page, not from memory, where the page has them.

Output: write ONE JSON file (UTF-8, a list of objects) to the path given in your task. Fields per object:
  commons_title        exact "File:..." title, or null
  painting_title       English title
  painter              full name ("unknown" / "Master of ..." allowed)
  year                 as on the source, e.g. "1657" or "c. 1640"
  period               e.g. Medieval, Renaissance, Baroque, Rococo, Neoclassicism, Romanticism, 19th century academic, Modern
  style                short, e.g. "Dutch Golden Age", "Italian Baroque"
  country              where the painter worked
  painter_background   one of: catholic, protestant, jewish, secular, unknown
  background_basis     one short line: why (e.g. "worked in Catholic Antwerp, court painter", "Dutch Reformed Amsterdam")
  museum               current location or "unknown"
  verses               the verses shown, e.g. "Genesis 21:14"
  moment               one short line: which moment of the story
  in_alper             true if the work is on the Alper list given in the task, else false
  fame                 one of: famous, known, obscure
  notes                anything a checker should know (uncertain attribution, copy after, nudity, cropped)
