# Scroll cinema, search and trust

Research checked 2026-09-27. Separate standards/documentation from our proposed placement hypotheses. No universal winning arrangement or ranking guarantee is established.

## Interaction contract

Map native scroll progress p=clamp((scroll-start)/(end-start),0,1) to the film's usable time range and the same content timeline. A paused video seeks to the requested time; stop scrolling means the scene settles and holds, reverse scroll seeks backward. Small bounded smoothing is optional. Autoplay must not simultaneously own that playhead. Direct chapter links set a corresponding scroll position. Avoid wheel interception and compulsory long snap sequences.

Plan reading plateaus and transitions before footage. Keep HTML copy stable long enough to read. Scene shifts should create or preserve the next copy-safe area. Inactive layers must be inert/noninteractive, not merely transparent. Scrolling out of the film releases a normal document containing service, trust, pricing and contact information. Provide Skip film and reduced-motion alternatives with all content visible. Do not make content access contingent on video download.

GSAP ScrollTrigger provides pin/scrub/timeline coordination, but is not itself a video decoder. Choose native video seeking versus a decoded frame sequence after device testing. Native seeking may need seek-friendly encoding and HTTP range support; frequent keyframes cost bytes. Frame sequences require bounded decoded memory and careful loading. No universal frame count, 1200vh scroll length, or all-intra encoding is mandatory. Test phones and Safari, not just desktop Chromium. Load a good hero poster promptly; defer noncritical media. A lower-resolution mobile asset may be more useful than cropping a huge desktop movie.

[GSAP official ScrollTrigger docs](https://gsap.com/docs/v3/Plugins/ScrollTrigger/) document scroll-linked progress, pinning and bounded smoothing. [web.dev video guidance](https://web.dev/articles/lazy-loading-video) distinguishes critical poster loading from deferred media. [W3C animation-from-interactions guidance](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html) explains disabling nonessential interaction-triggered motion; this particular criterion is AAA, not a blanket claim about AA compliance.

## SEO beneath the film

Keep service copy in meaningful HTML available without scroll/click. Film and canvas are presentation, not the sole storage of headlines or service descriptions. Use descriptive titles/headings and crawlable anchor links to useful service pages. Retain existing useful URLs or map redirects in an authorized migration. Avoid a single cinematic canvas replacing all tennis, pickleball, fitness, lessons and membership content.

Use factual location and service language naturally, not repeated keyword blocks. For NHHR, include North Haven and the actual club/service names in descriptive places while retaining creative display typography. Add accurate business name, address, phone and hours to visible contact content and appropriate LocalBusiness data; validate before publication. Do not invent availability, claims or testimonials. Structured data creates eligibility, not a ranking guarantee. A decorative background film does not automatically qualify a page as a dedicated video watch page.

Primary sources:
- [Google lazy-loaded content](https://developers.google.com/search/docs/crawling-indexing/javascript/lazy-loading): Google does not interact with a page to reveal content.
- [Google developer guidance](https://developers.google.com/search/docs/fundamentals/get-started-developers): canvas content is not indexed as page text.
- [Search Essentials](https://developers.google.com/search/docs/essentials): descriptive prominent language and crawlable links.
- [LocalBusiness data](https://developers.google.com/search/docs/appearance/structured-data/local-business): grounded location/business information.
- [Video search guidance](https://developers.google.com/search/docs/appearance/video): video discoverability is distinct from decorative use.

## Trust placement: an applied hypothesis, not a proven template

| Visitor question | Proposed placement | Evidence needed |
|---|---|---|
| Is this an established local business? | Small factual line near the introduction, expanded history later | Dated corroboration for founding/history; no unsupported continuous-operation claim |
| Will this program work for someone like me? | One relevant testimonial beside that service/program | Genuine quote, attribution, date/source, appropriate permission; preserve context |
| Are instructors credible? | Next to lesson/training choices | Verified names, current qualifications and specialties |
| Is the price clear? | In membership comparison, before joining | Current inclusions, fees, commitment, renewal/cancellation and support route |
| Are awards real? | Beside relevant claim or in an understated proof row | Issuer, exact award/category/year and link; never infer an award from directory praise |
| Where do I go? | Visit section and footer, easy mobile access | Accurate address, directions, phone and hours |

Do not manufacture a full testimonial carousel because a template expects one. Use modest numbers of relevant proofs, direct review-source access and readable text. Skip empty award sections. Do not place all proof at the bottom, or cover the hero with an unsupported badge wall. Test the arrangement through real user tasks when possible; do not claim conversion improvement before evidence.

[NN/g company information research](https://media.nngroup.com/media/reports/free/Presenting_Company_Information_on_Corporate_Websites_3rd_Edition.pdf) describes users' skepticism about curated testimonials and their comparison with outside reviews. This supports transparent sourcing, not a specific universally optimal pixel position. [Google review-rich-result guidance](https://developers.google.com/search/blog/2019/09/making-review-rich-results-more-helpful) excludes self-serving LocalBusiness/Organization review rich results, including embedded third-party widgets. Testimonials may still help visitors; do not promise search stars.
