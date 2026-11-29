# Project plan (draft for review)

## Purpose
Evaluate whether public restaurant discovery and reservation pages expose accurate, discoverable and understandable information. Technical SEO, semantic quality and observed AI visibility are distinct outcomes.

## Scope proposal
- Generic: HTTP status, indexing directives, canonical, sitemap, static HTML, structured data.
- Restaurant profile: name, location, opening hours, cuisine, menu/course and pricing information, reservation conditions, visible/structured data consistency.
- Semantic evaluation: clarity and completeness against explicit search intents, with evidence and uncertainty.
- External observation: actual search/citation results under recorded conditions, separately from heuristic scores.

## Architecture proposal
Observation input -> versioned rules/evaluators -> evidence-bearing findings -> report. Keep collection replaceable; first MVP consumes synthetic or explicitly supplied sanitized observations. No live crawler, external AI API, production integration or aggregate score in MVP. Prefer rule IDs, source URL/date, applicability, pass/fail/unknown/not-applicable and evidence references. Absence of evidence is not automatically a failure. Distinguish deterministic checks and judgment-based assessments.

## Milestones
0. Review reference implementation and primary sources; record reuse/license decision and rule validity.
1. Define MVP scope, observation/result contracts, threat model and acceptance criteria.
2. Implement deterministic offline checks and fixture-based CI.
3. Add restaurant-specific checks and Japanese-language fixtures.
4. Design semantic evaluation skills and validate inter-run consistency.
5. Consider controlled live collection and external search/citation observations only after security review.

## Open decisions
Language/runtime, distribution, license for original project code, rule format and exact MVP checks require review. No production target or private integration is assumed. Upstream reference: https://github.com/zubair-trabzada/geo-seo-claude (verify license and pinned revision before reuse). No upstream code is copied in this bootstrap.
