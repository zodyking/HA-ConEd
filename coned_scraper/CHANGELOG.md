# Changelog

## 1.3.108

### Fixed
- Android tablet white screen: restore the November 1.3.102 page load (Vite module script and CSS file). The December Android panel changes in 1.3.106 and 1.3.107 replaced that working load path. December bill, payee, and popup fixes stay in place.

## 1.3.107

### Fixed
- Android tablet white screen: ship a classic (non-module) IIFE bundle so Home Assistant's WebView iframe actually runs the UI. Also redirect ingress URLs that omit a trailing slash, and fill the iframe with `%` height instead of `100vh`

## 1.3.106

### Fixed
- The add-on UI loads on Android tablets in the Home Assistant app. Ingress now sets a base URL so scripts and styles resolve, and PDF.js is loaded only when a bill PDF is opened

## 1.3.105

### Fixed
- After login, dismiss Con Edison's "What's new?" overlay (CLOSE / X) so the scraper can read the account page instead of hanging behind the popup

## 1.3.104

### Changed
- Payee summary attributes are a `payees` list and `payees_by_id` map (balance, days owing, amount to pay) for whatever payees are configured — names are labels, not attribute keys
- ConEd Connect integration version 1.1.4

## 1.3.103

### Fixed
- ConEd Connect now matches leftover MQTT unique_ids (`ConEd_*`) on auto-install and updates every sensor, including payee summary
- One failed addon endpoint no longer leaves the rest of the ConEd Connect sensors stale
- Payee breakdown copy and numbers add up to the bill: 50/50 odd-cent splits cover the balance, and each line is this bill's share plus unpaid amounts or credits from earlier dates

## 1.3.102

### Fixed
- Rollover payee amounts now add up to the Con Edison bill to the penny. Leftover cents stay on the cycle charge instead of drifting onto the next bill

### Added
- A late fee is charged to the payee who missed the due date. If both missed it, they split it evenly, and the line points to that bill PDF

## 1.3.101

### Fixed
- A rollover credit is shown with a minus, so the cycle charge and the credit add up to the amount that payee owes

## 1.3.100

### Changed
- Payee breakdown lists each dated underpayment or credit on its own. The extra rollover total is left off when those lines already add up to it
- The open billing period uses the prior month’s rate until this period is billed, and the day detail marks it “(Rates Estimated From Prior Month)”

### Added
- The usage calendar alternates colors between billing periods and marks each period’s start and end

## 1.3.99

### Added
- Payee breakdown lists the cycle charge and the rollover balance, plus the bill date of any unpaid amount
- Payees & Payments can start bill only or rollover at more than one month. Each switch applies from that month forward
- The ledger notes the first bill of a switch and when each method fits

### Changed
- Rollover counting starts at the switch. Earlier bills stay on the method they already used, and a later rollover switch starts from zero again

## 1.3.98

### Fixed
- Payee splits use the billing cycle’s new charges. Con Edison’s rolled-over balance stays with the payee who underpaid, instead of being divided by responsibility percent
- Rollover view lists why a portion is higher, for example “$50 from 10/15/26 underpayment”

## 1.3.97

### Added
- Ledger and History open from the last successful data, then refresh in the background with an updating status
- Payees & Payments can clear the rollover balance from a chosen month, and undo that clear
- Usage calendar prices each day with that billing period’s actual all-in rate

### Changed
- Usage calendar fits a phone: compact day cells, larger month controls, and usage and cost in a panel under the grid

### Fixed
- Rollover keeps overpayment credits, so the next bill is reduced instead of charging the full portion again
- Ledger, bill history, and scraped data no longer fail on mixed timezone dates, null kWh, non-object charge JSON, or an unbounded scrape load
- Meter fetches time out and no longer pile up; PDF parsing no longer blocks the API; a cancelled scrape still closes the browser

## 1.3.96

### Added
- Daily Usage calendar shows today (even while data is still arriving) and current billing-period start/end markers
- Clear “tap a day / View chart” affordance so the 15-minute chart is discoverable

### Changed
- Calendar layout restyled to match the add-on theme (period badge, legend, today ring)
- TTS now uses the same Home-Delivery Supervisor path: `tts.speak` with the TTS engine `entity_id`, then a legacy service fallback

## 1.3.95

### Added
- Daily Usage now opens on a month calendar with each day's total kWh and estimated dollar amount
- Clicking a calendar day opens the existing 15-minute usage chart, with a Calendar control to return

### Changed
- Day-to-day chart arrows are removed; month paging on the calendar is how you move between days
- All TTS announcements now call Home Assistant `tts.speak` with cache enabled, targeting the TTS device when available

### Fixed
- TTS no longer falls back to deprecated `tts.*_say` services

## 1.3.94

### Fixed
- Year-aware PDF auto-download for duplicate month ranges (e.g. MAY - JUN 2025 vs 2026)
- Bill history scrape deduplicates duplicate DOM rows

### Changed
- Version bump for Home Assistant add-on store update detection

## 1.3.93

### Fixed
- PDF auto-download now distinguishes bills with the same month range across different years (e.g. MAY - JUN 2025 vs 2026)
- Bill history scrape deduplicates duplicate DOM rows so ledger entries are not doubled

## 1.3.92

### Changed
- Documented Home Assistant add-on version source (`config.yaml`) and store refresh steps

## 1.3.91

### Fixed
- Late payment detection no longer flags recent payments as late fees
- Late fees capped at legal 1.5% per month maximum
- PDF parsing improvements for due date, kWh, and cost fields
- Bill details no longer wiped on failed PDF re-parse
- Cost/projected bill fallbacks from meter forecast when PDF data is missing

## 1.3.90

### Fixed
- Initial release of late-fee and PDF parsing fixes (version bump for HA update detection)
