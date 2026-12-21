# Link check: data/corpus/items.jsonl (branch develop)

Run on 2026-10-28. Each of the 187 URLs was fetched once with a desktop Chrome User-Agent (redirects followed, 20 s timeout, 6 in parallel); every non-ok item that was not a plain 403 was fetched a second time over HTTP/1.1 at low parallelism, and the more definite result is kept.

Headline share = share of the headline's content words (stopwords removed) found in the page title or the first 50 kB of the page. Date check looks for the item date as YYYY-MM-DD and common written forms anywhere in the page.

## Counts

| class | items |
|---|---|
| ok | 114 |
| weak | 2 |
| blocked | 48 |
| gone | 16 |
| error | 7 |
| total | 187 |

Of the 114 ok items, 111 also show the item date on the page.

Blocked means the site refused a script (403/401/429, a Cloudflare or captcha page, or a JS-only shell), so the story was not seen; it is not evidence that the link is wrong.

## Gone and weak items

| id | class | url | status | share | suggested replacement |
|---|---|---|---|---|---|
| D1-005 | gone | https://www.nippon.com/en/news/reu20210322KBN2BD05J/ | 404 | 0.0 | none found |
| D1-010 | gone | https://www.nippon.com/en/news/reu20210324KBN2BG16Q/ | 404 | 0.1 | https://www.inkl.com/news/japan-urges-support-for-fire-hit-renesas-as-global-chip-woes-deepen |
| D1-011 | gone | https://www.nippon.com/en/news/reu20210329KBN2BL06F/ | 404 | 0.0 | https://www.thestar.com.my/tech/tech-news/2021/03/29/renesas-says-damage-from-fire-at-chip-factory-worse-than-first-thought |
| D1-016 | gone | https://www.nippon.com/en/news/reu20210331KBN2BN07U/ | 404 | 0.0 | https://www.inkl.com/news/renesas-executive-says-financial-impact-of-fire-limited-in-mid-term |
| D1-020 | gone | https://www.nippon.com/en/news/reu20210419KBN2C60GD/ | 404 | 0.0 | https://www.thestar.com.my/tech/tech-news/2021/04/19/renesas-says-plans-to-restore-full-production-of-fire-damaged-chip-plant-by-end-may |
| D1-022 | gone | https://www.nippon.com/en/news/reu20210428KBN2CF1AD/ | 404 | 0.0 | https://www.timeslive.co.za/motoring/news/2021-04-28-honda-to-suspend-three-japanese-plants-in-may-due-to-chip-shortage/ |
| D1-024 | gone | https://www.nippon.com/en/news/reu20210601KCN2DD21J/ | 404 | 0.083 | https://www.thestar.com.my/tech/tech-news/2021/06/01/renesas-to-restore-fire-hit-chip-plant-to-100-capacity-around-mid-june |
| D2-025 | gone | https://logistics.org.uk/logistics-magazine-portal/logistics-magazine-news-listing/auto-restrict-folder/08-04-21/first-ships-from-suez-canal-arrive-at-felixstowe | 404 | 0.0 | none found |
| D3-002 | gone | https://nxp.com/company/about-nxp/newsroom/NW-NXP-PROVIDES-FACILITIES-TEXAS | 404 | 0.091 | none found |
| D3-010 | gone | https://www.nxp.com/company/about-nxp/newsroom/NW-NXP-RESUMES-OPERATIONS-AUSTIN | 404 | 0.077 | https://www.sec.gov/Archives/edgar/data/1413447/000141344721000021/nxpaustinproductionupdate2.htm |
| D3-011 | gone | https://infineon.com/cms/en/about-infineon/press/press-releases/2021/INFXX202103-054.html | 200, redirect to homepage | 0.176 | none found |
| D3-014 | gone | https://infineon.com/cms/cn/about-infineon/press/press-releases/2021/INFXX202105-066.html | 200, redirect to homepage | 0.143 | https://www.infineon.com/assets/row/public/documents/corporate/investors/presentations/2021/infxx202105-066e.pdf |
| D4-015 | gone | https://www.bnnbloomberg.ca/business/company-news/2024/10/21/maersk-raises-guidance-again-as-red-sea-attacks-boost-rates/ | 200, redirect to homepage | 0.0 | https://www.supplychainbrain.com/articles/40532-maersk-raises-guidance-again-as-red-sea-attacks-boost-rates |
| DX-021 | gone | https://www.bnnbloomberg.ca/nxp-seeks-tax-breaks-for-2-6-billion-chip-expansion-in-austin-1.1764400 | 200, redirect to homepage | 0.0 | https://www.bloomberg.com/news/articles/2022-05-11/nxp-seeks-tax-breaks-for-2-6-billion-chip-expansion-in-austin |
| DX-039 | gone | https://infineon.com/cms/en/about-infineon/press/press-releases/2023/INFXX202311-022.html | 200, redirect to homepage | 0.125 | none found |
| DX-043 | weak | https://www.austinchronicle.com/daily/news/2024-01-12/will-the-grid-hold-up-arctic-blast-not-expected-to-be-as-severe-as-2021s/print | 200 | 0.143 | https://www.austinchronicle.com/news/will-the-grid-hold-up-arctic-blast-not-expected-to-be-as-severe-as-2021s-12947722/ |
| DX-045 | weak | https://www.austinchronicle.com/news/2024-01-19/state-grid-weathered-cold-snap-despite-record-demand/print | 200 | 0.125 | https://www.austinchronicle.com/news/state-grid-weathered-cold-snap-despite-record-demand-12945332/ |
| DX-060 | gone | https://bell-labs.com/about-us/news/releases/2025/02/28/nokia-completes-acquisition-of-infinera-to-create-innovation-powerhouse-in-optical-networks-with-the-scale-to-power-the-data-center-revolution | 410 | 0.0 | https://www.nokia.com/newsroom/nokia-completes-acquisition-of-infinera-to-create-innovation-powerhouse-in-optical-networks-with-the-scale-to-power-the-data-center-revolution/ |

Notes on the replacements:

- D1-005: search found only the dead nippon.com copy and different Reuters/BI write-ups; Insurance Journal 2021/03/22 is a different headline.
- D1-010: Reuters copy on inkl; verified: share 1.0, date 2021-03-24 on page.
- D1-011: Reuters copy on The Star; verified: share 1.0, date on page (itnews.com.au copy also verified).
- D1-016: Reuters copy on inkl; verified: date 2021-03-31 on page; title now reads 'Renesas CFO says...'.
- D1-020: Reuters copy on The Star; verified: title matches headline, date 2021-04-19 on page.
- D1-022: Reuters copy on TimesLIVE; verified: share 1.0, date on page.
- D1-024: Reuters copy on The Star; verified: share 1.0, date on page.
- D2-025: search returned only the dead logistics.org.uk URL.
- D3-002: only reprints/aggregators (printedelectronicsnow returns 526, investors.nxp.com 403); no clear same-outlet copy.
- D3-010: same release as Exhibit 99.1 of NXP 8-K filed 2021-03-11 (per search); not fetchable here, SEC refuses undeclared scripts.
- D3-011: infineon.com /cms/cn/ copy from search now 404; no other same-outlet copy.
- D3-014: Infineon's own PDF of the release; verified: share 1.0, '4 May 2021' in PDF.
- D4-015: Bloomberg copy on SupplyChainBrain; verified: share 1.0, date 2024-10-21 on page.
- DX-021: Bloomberg original, same headline and date in search; bot wall here (403), so not fetched.
- DX-039: only trade-press reprints (one dated 2023-11-16, returns 526); no clear same-outlet copy.
- DX-043: same outlet; the /print suffix is what breaks the URL; verified: share 1.0, date 2024-01-12 on page.
- DX-045: same outlet; the /print suffix is what breaks the URL; verified: share 1.0; page dates it 2024-01-18 (item 2024-01-19 is the issue date in the old URL).
- DX-060: Nokia newsroom (Bell Labs is part of Nokia); verified: share 1.0, date 2025-02-28 on page.

## Errors

- D1-015 https://www.asiae.co.kr/en/article/2021033109000748991: no response (ReadError); connection reset for the whole site from this network, homepage included; says nothing about the article.
- D2-012 https://www.asiae.co.kr/en/article/2021032815062864660: no response (ReadError); connection reset for the whole site from this network, homepage included; says nothing about the article.
- D4-019 https://www.africanews.com/2025/04/17/egypts-revenue-from-the-suez-canal-plunged-sharply-in-2024/: 406; HTTP 406 with empty body, Euronews group sites; most likely bot filtering.
- D5-013 https://euronews.com/my-europe/2025/07/24/eu-hails-progress-on-chinas-rare-earth-curbs-but-insists-trade-be-rebalanced: 406; HTTP 406 with empty body, Euronews group sites; most likely bot filtering.
- DX-005 https://www.asiae.co.kr/en/article/2021021910412294524: no response (ReadError); connection reset for the whole site from this network, homepage included; says nothing about the article.
- DX-008 https://www.asiae.co.kr/en/article/2021022209264301964: no response (ReadError); connection reset for the whole site from this network, homepage included; says nothing about the article.
- DX-009 https://www.asiae.co.kr/en/article/2021030616302750333: no response (ReadError); connection reset for the whole site from this network, homepage included; says nothing about the article.

## Other notes

- All seven Reuters copies on nippon.com (reu... URLs) now return 404 (nippon.com appears to have dropped its Reuters feed archive); six of the seven have a verified syndicated copy.
- The two Austin Chronicle links are weak only because of the trailing /print, which now redirects to an unrelated article.
- DX-004 counts as ok, but its headline field is just the section label 'Semiconductor shortages'; the page title is 'Natural disasters further tighten global chip supply'.
- Full per-item rows (status, final URL, title, share, words found and missing, date match, both passes) are in link_check.json.
