# Lighthouse constructs — source survey

Goal: source a list of **key effects / constructs** per discipline so the
Lighthouse front-end can attach annotated reading lists to each one.

## TL;DR

| Domain | Best source | Format | Yield |
|---|---|---|---|
| Social psychology | OpenStax *Psychology 2e* ch. 12 + Lumen *Principles of Social Psychology* glossary | clean term/definition | **384 terms** (~40 named "effects/biases/heuristics") |
| Microeconomics | OpenStax *Principles of Microeconomics 3e* ch. 1–20 | clean term/definition | **313 terms** (income effect, substitution effect, externalities, …) |
| Linguistics | LibreTexts *Essentials of Linguistics 2e* (Anderson et al.) | **no glossary** — fall back to subsection titles | 163 topical entries — usable as a curriculum skeleton, **not** as a list of named effects |

## Source assessment

### OpenStax — gold standard
Each book has per-chapter `pages/{N}-key-terms` URLs containing a flat
`<dl><dt>term</dt><dd>definition</dd></dl>` glossary. Roughly the cleanest
scrape target you'll find anywhere in OER. URLs are stable and predictable,
so all you need per book is the slug and the chapter range.

Books used here:
- `psychology-2e` — chapter 12 covers social psychology (62 terms incl.
  Asch effect, bystander effect, cognitive dissonance, in-group bias…)
- `principles-microeconomics-3e` — 20 chapters (~313 terms total)

OpenStax does **not publish a linguistics textbook**, which is the main
reason linguistics has to come from elsewhere.

### LibreTexts — variable per book
LibreTexts is a wiki-style platform. Some books include a back-matter
`zz:_Back_Matter/Glossary` page; many do not. *Essentials of Linguistics 2e*
(the standard intro-linguistics OER) does **not** have a consolidated
glossary. To get something useful, the scraper falls back to harvesting
subsection titles from each chapter page (e.g. "International Phonetic
Alphabet", "Stress", "Semantic roles"). Treat these as curriculum chapters,
not as named effects.

### Lumen Learning — same content, better-shaped HTML
Lumen Learning hosts the original Stangor *Principles of Social Psychology*
(the same textbook LibreTexts mirrors) with a single back-matter glossary
page of ~322 terms in `<p><strong>Term</strong> definition</p>` form.
Including this gives the social-psychology pile much more coverage than
OpenStax alone.

## Findings on "effects" specifically

The user's framing was "key effects." How well does that frame fit each
domain?

- **Social psychology — excellent fit.** ~40 entries are explicitly named
  effects, biases, heuristics, or fallacies (Asch effect, bystander effect,
  black-sheep effect, availability heuristic, confirmation bias, …). The
  rest of the 384 are still useful constructs (attitudes, conformity, group
  polarisation, prosocial behaviour).
- **Microeconomics — partial fit.** Only ~6 entries are named "effects" or
  "laws" (income effect, substitution effect, antitrust laws, usury laws).
  The discipline organises itself around **mechanisms and concepts**
  (elasticity, externalities, marginal cost, monopolistic competition)
  rather than "Effect of X." Recommendation: re-frame the lighthouse for
  this domain as "key concepts," not "key effects."
- **Linguistics — poor fit from textbook glossaries.** Linguistics does
  have famous named effects (McGurk effect, garden-path, Stroop in
  reading research, frequency effect, recency effect), but they are not
  the units of an intro syllabus. The intro textbook organises around
  **levels of analysis** (phonetics, morphology, syntax, semantics,
  pragmatics) and **phenomena/principles** (Cooperative Principle, IPA,
  syllable structure). Recommendation: either (a) re-frame as "key
  phenomena/principles" and use subsection titles, or (b) source a list
  of named effects from a more specialised reference (psycholinguistics
  handbooks, Wikipedia's
  [List of cognitive biases](https://en.wikipedia.org/wiki/List_of_cognitive_biases)
  has linguistics-adjacent ones).

## Other sources worth considering next

If "key effects" is the durable framing, OpenStax + LibreTexts will not
be enough on their own. Candidates to evaluate:
- **Wikipedia category trees** (e.g. *Category:Psychological effects*,
  *Category:Cognitive biases*, *Category:Microeconomics*) — broad and
  curated, but inconsistent depth.
- **APA Dictionary of Psychology** (https://dictionary.apa.org/) — high
  quality, definitions are short; ToS unclear for scraping.
- **SIL Glossary of Linguistic Terms** (https://glossary.sil.org/) — best
  free linguistics glossary, structured, scrapeable.
- **Handbook chapter tables of contents** (Oxford Handbooks, Annual
  Review series) — high-prestige curated lists; metadata via Crossref.
- **Wikipedia's "List of effects"** is itself a starting catalogue but is
  cross-disciplinary, mixing physics, optics, and psychology.

## Repo layout

```
scrape.py            # all three scrapers in one file (~250 LOC)
requirements.txt     # requests, beautifulsoup4
data/
  social_psychology.json
  microeconomics.json
  linguistics.json
```

Run:

```sh
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scrape.py
```

Each JSON entry:

```json
{
  "term": "bystander effect",
  "definition": "situation in which a witness or bystander does not volunteer to help…",
  "source": "OpenStax Psychology 2e",
  "source_url": "https://openstax.org/books/psychology-2e/pages/12-key-terms",
  "chapter": "12: Social Psychology"
}
```
