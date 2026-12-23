---
status: current
last_reviewed: 2026-12-23
---

# Brief: site in separate pages, style variants, pricing model

From the owner, 2026-12-23, after reading the site at `lantri.westerweel.work/site/`. He likes
it a lot. The content, the honest tone and the proof-first approach stay. This brief follows
the [story redesign brief](story-redesign-brief.md).

## Separate pages

The single page is too long to scroll: seven numbered sections, each with its own interactive
example. Split it. The home page is the product in a nutshell; the rest are pages of their own.

| Page | Content |
|---|---|
| Home | The promise, one finding as proof, the three steps in one line, the demo button |
| The proof | The three findings and the decide-it-yourself example |
| What you get | The one-pager and the appendices |
| Price | Open source next to SaaS, with the questions below it |
| Trust | Privacy, EU, the model, what it is not |
| Open source | Licence, repository, running it yourself |

"For whom" can stay on Home as a short block.

Found while reading: opening the address with `#prijs` on a cold load landed on section 02
(the proof), not on the price. A click on "Prijs" in the menu did land correctly.

## Style variants

The owner wants previews of a few other style flavours, next to the current one (cream, dark
green, serif). Deliver the home page in three more:

1. Business and clean: white, sans-serif, one accent colour.
2. Dark: the lantern as the image, light on dark.
3. Editorial: more newspaper or report, few boxes.

Mail the previews to the owner; he and the agent review them together.

## Mail address

Every contact link goes to the owner's personal address today (two visible, seven mailto
buttons). It becomes `hallo@lantri.nl`. That needs a mailbox or alias and the DNS records for
`lantri.nl`.

## Pricing model

The site says "one offer: a one-off scan, on request". The owner's model is this:

| | Who hosts | Who pays the model use | Help |
|---|---|---|---|
| Open source | Customer | Customer, own key | None |
| SaaS, do it yourself | Lantri | Customer, own key | None |
| SaaS with consultancy | Lantri | Customer or package | Hours from the owner or a partner |
| SaaS including tokens | Lantri | Lantri, in the price | Optional |

For the token package: do not price on the number of sources (one Drive holds 10 or 10,000
documents) or on company size (it says what a customer will pay, little about use). What
drives cost is documents read, times standards, times scans. Price on **documents per scan and
number of standards**, with a number of scans per year. Enterprise is a custom agreement above
the top band.

### Market, December 2026

Dutch figures, almost all from sellers themselves; guide prices, not a tariff.

| What | Price |
|---|---|
| Gap analysis or baseline, SME | Mostly EUR 2,500 to 7,500, outliers to 15,000 |
| Cheap fixed-price baseline | EUR 795 to 1,450 |
| Consultant per day | EUR 800 to 1,500 |
| Dutch ISMS tools | EUR 49 to 109 a month entry; EUR 1,850 to 4,250 a year full |
| Vanta, Drata, Secureframe | About USD 7,500 to 15,000 a year |

### First proposal

An estimate from that market, not calculated from cost. Not decided by the owner yet.

| Offer | Price |
|---|---|
| Open source | Free |
| One audit-prep scan, up to 250 documents, two standards, tokens included | EUR 750 to 950 |
| Scan with one day of consultancy | EUR 1,950 to 2,450 |
| SaaS do it yourself, own model key | EUR 99 to 149 a month |
| SaaS including tokens, up to 1,000 documents, four scans a year | EUR 249 to 349 a month |
| Enterprise | On request, from about EUR 7,500 a year |

For consultants with several customers: a bundle, for example ten scans for the price of seven.

### What the agent must supply

- **Cost per scan**: tokens per document and per standard, from the evaluation, so the bands
  (250, 1,000) and the margin can be checked.
- A bring-your-own-key path for the do-it-yourself tiers.

## "What you want to know before you say yes"

This must be sharp. The six questions today cover documents, EU, the model, standard text,
sources and source code. Add what a buyer asks:

- What does it cost, and what does that depend on?
- How long does a scan take, and what do I have to arrange?
- Which model reads along, and where does the text go?
- What do you keep, and when is it deleted?
- What is the difference between running it yourself and SaaS?
- Who is behind it, and who helps when something goes wrong?

The answer on EU hosting and training says "plan, not a commitment yet". That is honest, but a
buyer preparing ISO 27001 stops there. It has to be a commitment before anything is sold, and
it depends on the model provider: `claude -p` on the owner's subscription is for development
only.

## Not checked

The mobile layout and the English version.
