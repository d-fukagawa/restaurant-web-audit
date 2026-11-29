# Reference implementation review — Issue #2

Status: proposal for review, not an approved specification. Reviewed 2026-11-30 (JST). Scope: public source inspection only; no installation, execution, real restaurant audit, or upstream code copied. Bootstrap PR #1 remains separate; its proposed security boundary was followed.

## 1. Provenance and reuse
Upstream: https://github.com/zubair-trabzada/geo-seo-claude
Pinned commit: [989cae01e8ebbc42a9ec798eb9e7cb423f5ec89c](https://github.com/zubair-trabzada/geo-seo-claude/commit/989cae01e8ebbc42a9ec798eb9e7cb423f5ec89c).
[LICENSE](https://github.com/zubair-trabzada/geo-seo-claude/blob/989cae01e8ebbc42a9ec798eb9e7cb423f5ec89c/LICENSE) is MIT, copyright 2026 Zubair Trabzada. If code or substantial portions are reused later, preserve the copyright and permission notice; separately review dependency licenses. Proposal: independently implement the selected rules; do not import scripts, prompts, installers or numerical rubrics. Our own project license remains undecided.

## 2. Architecture observed
The main skill routes commands; an audit skill discovers pages, delegates to five specialist agents, and aggregates findings. Python helpers collect HTML/robots/sitemap and compute passage scores. Specialist skills cover citation readiness, crawlers, llms.txt, brand mentions, platform optimization, schema, technical SEO and content. Reporting, comparisons and commercial workflow skills are ancillary. This is useful as a decomposition reference, not proof of the validity of its metrics.

Pinned source paths (all relative to the commit above):
- geo/SKILL.md lines 63–148: orchestration, weights, specialists.
- skills/geo-audit/SKILL.md lines 25–163: discovery, limits, delegation, score and severity.
- scripts/citability_scorer.py lines 26–100, 247–308: whitespace tokenization, English patterns, fetching and passage scoring.
- scripts/fetch_page.py lines 36–200, 210–321, 325–350, 414–470: fetch/parse, robots, llms.txt, sitemaps.
- skills/geo-technical/SKILL.md lines 26–367, 368–440: eight scored technical areas plus agent-readiness signals.
- skills/geo-crawlers/SKILL.md lines 25–119: bot taxonomy.
- skills/geo-schema/SKILL.md lines 27–143: markup detection/validation and type guidance.
- skills/geo-content/SKILL.md lines 31–226: content rubric, word count, readability, freshness.
- skills/geo-platform-optimizer/SKILL.md lines 25–220: platform rubrics.
- skills/geo-brand-mentions/SKILL.md lines 25–200: platform weights.
- skills/geo-llmstxt/SKILL.md lines 33–211: format and scoring.
These are review anchors, not exhaustive line-by-line certification.

## 3. Evidence sources
All public documentation below accessed 2026-11-30. Rules must record the source, version/review date and applicability; official recommendations, protocol requirements, local policy, and hypotheses are distinct. Links may change.

| ID | Primary source |
|---|---|
| G1 | [Google generative AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) |
| G2 | [Google AI features](https://developers.google.com/search/docs/appearance/ai-features) |
| G3 | [Google technical eligibility](https://developers.google.com/search/docs/essentials/technical) |
| G4 | [Google pagination](https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading) |
| G5 | [Google canonicalization](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) |
| G6 | [Google JS SEO](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics) |
| G7 | [Google LocalBusiness](https://developers.google.com/search/docs/appearance/structured-data/local-business) |
| G8 | [Google structured data guidelines](https://developers.google.com/search/docs/appearance/structured-data/sd-policies) |
| G9 | [Google helpful content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content) |
| G10 | [Google-Extended](https://developers.google.com/crawling/docs/google-extended) |
| G11 | [Google documentation changes](https://developers.google.com/search/updates) |
| G12 | [Google review snippets](https://developers.google.com/search/docs/appearance/structured-data/review-snippet) |
| O1 | [OpenAI bots](https://developers.openai.com/api/docs/bots) |
| A1 | [Anthropic bots](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) |
| P1 | [Perplexity crawlers](https://docs.perplexity.ai/docs/resources/perplexity-crawlers) |
| R1 | [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309) |
| S1 | [Schema.org Restaurant](https://schema.org/Restaurant) (development vocabulary at review time; pin a released vocabulary for implementation) |
| L1 | [llms.txt proposal v2.1](https://llmstxt.org/) (modified 2026-11-28) |

## 4. Rule inventory and decisions
D = deterministic on supplied observations; S = semantic judgment; O = external observation. Adopt/adapt/defer/reject are proposals. A check may be deterministic even when its SEO significance is only a heuristic. No claim of ranking improvement.

| Candidate ID | Upstream area / check | Method | Evidence basis | Decision and scope |
|---|---|---|---|---|
| HTTP-01 | HTTP status, redirect and HTTPS | D | G3; local policy | Adopt status observation; evaluate intended public pages; redirect chain completeness requires supplied evidence. |
| IDX-01 | meta robots and X-Robots-Tag | D | G2/G3/G6 | Adopt; compare against explicit intended indexability, not every page. Distinguish crawl denial from noindex. |
| IDX-02 | canonical syntax and conflicts | D | G5 | Adapt; canonical is a signal, not an unconditional required tag; compare HTML/header and declared intent. No inference of Google-selected canonical. |
| IDX-03 | pagination | D | G4 | Adapt; distinct pages should have distinct URLs/canonical; no blanket canonical to first page. |
| IDX-04 | duplicates, parameters, facets, hreflang, crawl depth | D/S | G4/G5; local policy | Adapt later; explicit page taxonomy and sample graph needed. Do not infer index bloat from one page. |
| ROB-01 | robots parsing / access per bot and URL | D | R1 + provider docs | Adapt; implement proper group/longest-match semantics and status handling; no global allow/deny score. |
| ROB-02 | bot purpose and operator policy | D | O1/A1/P1/G2/G10 | Adapt; search, training, user-requested and other product controls separated. |
| ROB-03 | real crawler reachability/WAF | O | O1/P1 | Defer; robots declaration is not actual access; ordinary UA simulation cannot establish bot access. No WAF bypass instructions or automatic allowlists. |
| MAP-01 | sitemap XML and listed URLs | D | local policy; G3/G5 | Adopt limited syntax/consistency checks on supplied data; absence alone is not an indexing failure. |
| HTML-01 | initial HTML headings, title, main content, links | D | G1/G6; local policy | Adopt evidence extraction; missing title/heading or text length alone does not prove ranking loss. |
| HTML-02 | initial vs rendered content and links | D | G6 | Adapt; compare supplied snapshots only; no universal JS-crawler assumption, no browser collection yet. |
| SCHEMA-01 | structured data syntax/types | D | S1/G7/G8 | Adopt JSON-LD parse; separate vocabulary conformance, Google feature eligibility, and project completeness. Other syntaxes later. |
| SCHEMA-02 | required/recommended fields | D | G7/G8/S1 | Adapt per type and page; no universal required fields, no AI-specific schema requirement. |
| SCHEMA-03 | visible data vs structured data | D/S | G8/G12; local policy | Adopt clear contradictions; semantic ambiguities need review. No fabricated reviews, ratings or offers. |
| TECH-01 | mobile layout, content parity, accessibility | D/S/O | local usability policy | Defer measurements until browser evidence; don't infer mobile quality from viewport tag. |
| TECH-02 | Core Web Vitals, TTFB, caching, images, CDN | D/O | measurement methodology not yet reviewed | Defer; lab/field distinction and conditions required. No automatic score from asset count. |
| TECH-03 | security headers and TLS | D/O | separate security policy | Defer as separate audit; not a GEO score. No probing real systems. |
| TECH-04 | RFC 8288 discovery, markdown negotiation | D/O | upstream hypotheses; standards review pending | Defer experimental signals; not search eligibility requirements. |
| SEM-01 | citation readiness | S | G1/G9; hypothesis | Adapt to fact extraction with evidence and query relevance; reject English word-count thresholds and regex scoring. |
| SEM-02 | E-E-A-T, readability, freshness, authorship | S | G9; local policy | Adapt to trust, accuracy, context, freshness; reject numerical E-E-A-T proxy and universal word counts. |
| SEM-03 | AI-generated content detection | S | G9 | Reject authorship inference from writing style; evaluate usefulness/accuracy regardless of origin. |
| LLM-01 | llms.txt presence and format | D | L1/G1 | Defer optional compatibility signal; Google Search says it does not use the file. No absence penalty or assertion of adoption by all providers. |
| EXT-01 | brand mentions / platform scores | O | upstream correlations unvalidated | Defer actual observations; reject fixed platform weights and correlation-as-causation. |
| EXT-02 | AI citations / platform-specific recommendations | O/S | G1/G2/O1/A1/P1 | Defer; measure actual citations and correctness under specified query/product/date/locale; no guaranteed placement. |
| REPORT-01 | evidence reports / comparison | D | project policy | Adopt rule-versioned findings and comparison of like-for-like observations. PDF and CRM/proposal workflow out of MVP. |
| SCORE-01 | composite GEO score | D/S | upstream proprietary rubric, not provider spec | Reject for MVP; weights 25/20/20/15/10/10 lack validated calibration to actual search/citations for this domain. |

## 5. Material defects and counterexamples
- Bot taxonomy: upstream crawler skill treats GPTBot blocking as a search visibility problem. O1 explicitly allows search permission independent of training. A1 distinguishes ClaudeBot, Claude-SearchBot and Claude-User. P1 distinguishes PerplexityBot and Perplexity-User. Googlebot controls search crawling; Google-Extended is a distinct product token, not a Google Search ranking signal (G10). Evaluate operator-selected policy, never prescribe training opt-in. User-initiated fetchers can have different robots behavior; record provider-specific documentation.
- Robots implementation: the inspected helper tracks a single current agent, so consecutive user-agent lines in a shared group lose rules for earlier agents. It classifies any root disallow as blocked regardless of a more specific allow; wildcard fallback does not account for narrower disallows. RFC 9309 defines matching groups, longest path match, and preference for allow on ties. Use a maintained conformant parser or conformance fixtures. Treat HTTP errors/status according to protocol and provider behavior; robots.txt is not authorization or confidentiality control.
- Pagination: upstream recommends canonicalizing to first page or view-all; G4 recommends separate canonical URLs for distinct paginated pages. Do not apply blanket canonicalization to listing/filter pages.
- JS: upstream assumes AI crawlers do not execute JS; G6 describes Google's rendering/indexing path. Initial HTML availability is a resilience/portability signal, not evidence of every provider's behavior.
- Structured data: the vocabulary is not a universal set of mandatory properties. G7 specifies Google feature requirements, G8 requires truthful visible content, G12 adds review-specific restrictions. G1/G2 do not prescribe special AI schema. Upstream FAQ/HowTo assumptions are time-sensitive; G11 records removal of FAQ rich results in 2026. Do not prescribe them as GEO essentials.
- Citation and content: whitespace tokenization and English linguistic patterns bias Japanese text; passage-length targets (134–167 words), English readability and platform-specific 2,000-word targets are unsupported for this domain. G9 says E-E-A-T is not itself a specific ranking factor. Observed extractability and usefulness must not become a claim of citation probability.
- Brand/platform: even a valid correlation does not establish a causal ranking signal; fixed platform weights and source selection assertions are not provider-confirmed in this review. The upstream composite combines overlapping constructs; neither calibration nor predictive validity has been established here.
- Collection: inspected helpers accept target URLs and fetch remote data; a timeout or page count limit is not an SSRF, response-size or redirect safety boundary. This was not a full upstream security audit. Do not execute the upstream installer or collector as part of this project.

## 6. Restaurant-specific adaptation proposal
Page intent is essential: venue detail, area/cuisine listing, course/menu, booking entry, policy/info, private/session-specific pages. The site operator declares intended indexability; never require indexing private/account/checkout pages. A listing is not a single Restaurant entity.
- Venue detail: identify entity name and location, hours including exceptions, cuisine, menu/price context, reservation acceptance and terms where published. Schema.org acceptsReservations describes acceptance, not live seat availability.
- Course/menu: distinguish price per person vs per group, tax/service inclusion, dates, party-size bounds and conditions; report unknown when not given.
- Listing: entity links and pagination consistency; preserve distinctions among location, cuisine and filters. No blanket demand to index every facet.
- Freshness: capture observation time, advertised validity window and source; do not infer stale data from old page modification time alone.
- Semantic checks: can an answer be supported for a specific user intent, e.g. private room / budget / party size? Do not infer availability or suitability from missing text. No booking interaction.
- Use Japanese fact-centric examples; normalize full/half-width digits, yen separators, Unicode and whitespace with documented rules; preserve original evidence, avoid silently converting tax or time assumptions.

## 7. Proposed synthetic acceptance cases for Issue #3
Use only example.com and wholly fictional facts.
| Case | Expected |
|---|---|
| OAI-SearchBot allowed; GPTBot denied | Search-policy pass if desired; training denial not a failure. |
| Shared robots group with two agents and specific allow under root disallow | Correct URL-specific result for both agents. |
| robots unavailable due to missing observation | Unknown; not inferred blocked or allowed. |
| public listing page 2 declares canonical to page 1 despite different content | Finding with page-intent evidence; no automatic rewrite. |
| intended private page noindex | Not applicable to public-index check. |
| JSON-LD malformed | Syntax failure; no implication of ranking penalty. |
| visible course price 8,000円 per person vs structured price 9,000 JPY per person, same offer and validity | Evidence-backed conflict. |
| same price expressed ８，０００円 and 8000 JPY | No conflict after explicit normalization. |
| price lacks tax/service context or offer identity differs | Unknown, not false contradiction. |
| Japanese fact-rich short passage | No English length penalty; semantic fact coverage assessment only. |
| no llms.txt | Optional signal absent, no SEO failure. |
| rendered snapshot missing | Unknown for render parity, not a failure. |

## 8. MVP handoff and limitations
Propose offline checks HTTP-01, IDX-01/02, ROB-01/02, HTML-01, SCHEMA-01 and a bounded subset of SCHEMA-03; IDX-03/MAP-01/HTML-02 require sufficient observations and can be staged. Issue #3 decides exact scope, contracts, language and distribution. Each result should record rule ID/version, source/date, page intent, evidence reference, observation time and pass/fail/unknown/not-applicable; optionally severity separately from outcome. Do not confuse a technical observation with provider inclusion, actual citation or business impact.

Not verified: upstream runtime behavior, full source/test coverage, exact provider ranking algorithms, independent validation of cited correlation studies, Bing/Gemini-specific product behavior beyond Google Search documentation, performance thresholds, actual search outcomes, or Japanese semantic evaluator consistency. These are explicit non-MVP research items, not silently accepted claims. No implementation, CI, or live audit was run. No upstream files copied; only short identifiers and paraphrased observations. Public disclosure review: only public source URLs, generic architecture, synthetic cases; no operator-specific data or security configuration.

Feedback for future work: periodically re-check provider docs (especially bot roles and rich-result support); record changes separately from rule outcomes; add regression cases before changing rules. Avoid a single aggregate score until meaningful calibration exists.
