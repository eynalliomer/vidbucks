# Research check - 18 Nov 2026 (TRT)
Base: /Users/eyna/Downloads/brif.md (18 Nov ~01:30 TRT). Re-checked against primary pages today.

## Still current?
Yes. Optimizely status page still "Monitoring" (single update, 17 Nov 01:02 UTC), not "Resolved".
No CISA advisory, lawsuit or root-cause report found (search 18 Nov). YouTube: top week videos on the story
"Biggest Cyber Attack of 2026!" (Code Bear, 19:09, ~36.8k views in 9 h), "Hidden Malware Found on 178 Major Websites" (~18.8k).
No Turkish long-form explainer found in the top results.

## Confirmed on primary (Report URI, update 17 Nov 09:17 UTC)
- 1,611 snippets scanned, 188 infected, 178 orgs (sweep 19:24-19:59 UTC says 186 of 1,611: page not fully consistent).
- 169/188 still infected 20:56 UTC; 1/188 (TalkTalk) 21:52 UTC; all clean 23:11 UTC (17 Nov 02:11 TRT).
- Domains: 1688360.cc clientHold 17 Nov 00:37 UTC; webshell.lol clientHold 03:37 UTC (06:37 TRT); eil786npto9u5bq.icu no longer resolves.
- Wallets: ~7,040 USD by 19:25 UTC 16 Nov; update tables sum ~7,151 USD. StepSecurity estimate ~6,600 USD (The Hacker News). Bitquery ~2,260 USD (brief).
  Two wallet addresses were used BEFORE the injections -> "up to ~7 thousand dollars entered the wallets", never "7k stolen from victims".
- Wallets emptied 17 Nov 04:11-05:39 UTC (07:11-08:39 TRT).
- Sectors (sum 178): Banking&Finance 32, Tech&SaaS 23, Retail&Fashion 20, Streaming&Ent 12, News&Media 10, Airlines&Travel 9, Healthcare&Pharma 8, Industrial 8, Telecoms 7, Crypto&Trading 6, Insurance 6, Property 6, Food 5, Home 5, Nonprofit 4, Gambling 4, Prof services 4, Logistics 3, Automotive 3, Education 3.
- CSP (256 hosts of affected orgs crawled): no CSP 68, CSP allowed payload+theft 50, payload ran but connect-src blocked theft 17, payload blocked 24. (Categories sum 159; page does not explain the rest.) CSP claim from brief is NOW VERIFIED on primary.
- Payload rebuilt 26 times on 16 Nov.

## New since the brief
- Smartsheet's snippet was re-infected after a cleanup (The Hacker News) -> attacker still had access at that point.
- iOS: Coruna iframe for iOS <=18.6 visits, page reloads every 60 s; iOS 26 chain only collects device details so far; Cynet: "not a successful compromise of a physical iPhone or iPad". Coruna iOS 13.0-17.2.1, DarkSword iOS 18.4-18.7; patched 18.7.3+ and 26.3+.
- Cookies/screenshots sent only after an address swap; HttpOnly cookies unreadable; cross-origin payment iframes (Stripe/Adyen) unreadable.
- Optimizely to BleepingComputer adds: "We have blocked access to the vulnerable path and deployed a fix." "We have notified all affected customers."

## Corrections to the brief
- "Optimizely geliştirici blogu" (world.optimizely.com, Mark Stott) is a COMMUNITY blog by an Optimizely MVP who sells a security add-on, not an official Optimizely statement. Use as secondary only.
- BleepingComputer independently confirmed (urlscan) 11 sites: Zoom, KLM, GitLab, BBC, Scheels, CNN, American Girl, ManageBuilding, Smartsheet, Stamps.com, Salesforce. Fox News etc. are listed with urlscan links but the article does not say each was confirmed the same way.
- Optimizely status page wording is "a vulnerability in Experimentation"; the "signup flow" detail comes only from the statement to BleepingComputer.

## Sources read today
- https://status.optimizely.com/incidents/ftw0fh9wx43z
- https://blog.report-uri.com/worlds-largest-brands-infected-with-malware-via-optimizely/
- https://thehackernews.com/2026/11/hijacked-optimizely-scripts-served-card.html
- https://www.bleepingcomputer.com/news/security/optimizely-supply-chain-attack-infects-major-brands-sites-with-malware/
- https://world.optimizely.com/blogs/mark-stott/dates/2026/11/lessons-from-the-optimizely-web-experimentation-compromise/
- https://www.malwarebytes.com/blog/news/2026/11/cnn-bbc-zoom-and-other-sites-served-malicious-code-in-supply-chain-attack (search result, not read)
