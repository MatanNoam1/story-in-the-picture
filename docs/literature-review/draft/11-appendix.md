## נספח א: שאילתות הנתונים

המספרים בסעיף 2 התקבלו מהשאילתות הבאות. המספרים משתנים עם הזמן, ולכן כל שאילתה מצוינת עם תאריך ההרצה.


Data queries used in section 2 (all retrieved November 14, 2026):

- Europeana Search API (total records and content/metadata tier facets; demo key): https://api.europeana.eu/record/v2/search.json?wskey=api2demo&query=*:*&rows=0&profile=facets&facet=contentTier&facet=metadataTier . Retrieved November 14, 2026. Returned totalResults 63,132,490; metadata tier C 3,754,353 (6.0%); metadata tier 0 8,916,320 (14.1%).
- Met Collection API v1.1 (public-domain objects with images): https://collectionapi.metmuseum.org/public/collection/v1.1/search?isPublicDomain=true&hasImages=true&q=* . Retrieved November 14, 2026. Returned total 371,448.
- Wikidata SPARQL endpoint, https://query.wikidata.org/sparql , direct instances of painting (Q3305213), subclasses excluded. Retrieved November 14, 2026.
  - All paintings (1,086,520): `SELECT (COUNT(?p) AS ?n) WHERE { ?p wdt:P31 wd:Q3305213 }`
  - With depicts, P180 (206,291; 19.0%): `SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE { ?p wdt:P31 wd:Q3305213; wdt:P180 [] }`
  - With main subject, P921 (122,367; 11.3%): `SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE { ?p wdt:P31 wd:Q3305213; wdt:P921 [] }`
  - With depicts Iconclass notation, P1257 (60,258; 5.5%): `SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE { ?p wdt:P31 wd:Q3305213; wdt:P1257 [] }`

