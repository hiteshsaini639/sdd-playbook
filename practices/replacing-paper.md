# Replacing a paper sheet

People already fill in some paper forms: a checklist, an attendance
register, a scorecard. When software replaces one, they trust it if it
keeps what the paper did well and fixes what it did badly. Learned on a
shop's back office that moved its monthly paper sheets onto tablets.

- **Keep the paper's shape where people read it.** The month view is the
  paper's grid, and it prints one page per sheet, laid out like the
  original. Staff and inspectors already know how to read it.
- **Fix what the paper hides.** On paper, a blank box can mean "not done"
  or "nobody checked". On screen, each item is marked Done or Not done,
  and an item nobody marked is shown as unmarked.
- **Mark it during the day, not from memory at the month's end.** One tap
  on the phone or tablet in the shop, and it saves itself.
- **A sign-off replaces the signature.** The person responsible signs the
  month off, with remarks. That locks it, and the printout carries their
  name and the time.
- **A signed month never changes.** It is drawn from a copy taken at
  sign-off, so renaming or removing an item later does not rewrite it.
  Reopening it needs its own permission. The old sign-off stays in the
  history, and the month has to be signed again.
- **The owner edits the lists.** Each item has a start date and an end
  date, so an item added this month does not show as missed on the days
  before it existed.
- Keep scans of the originals in the repo's ignored private folder, and
  build the first lists from them.
- **When a sheet or message has sums, take each figure's meaning from what
  people already write, not only from how the owner describes it.** Before
  the spec is approved, work the formula on two or three real past reports
  from each place that writes one, and pick reports that use every kind of
  line (a cash out, a refund, a carry-over), not only the tidy one. If the
  software's sum and theirs disagree, ask which is meant before building.
  Learned when a shop's nightly cash report went into the back office: the
  spec took the owner's word that closing cash was counted before the cash
  out, and its worked example had no cash out. Both counters typed it after
  the cash out, so every day with one showed a false shortfall of its size.
  Their own WhatsApp reports added the cash out back. Found from the first
  week's production days and fixed by changing the sum to match them
  (FruitFitz 018/A2, I88, 28 Nov 2026).
- Let the first sheet set the pattern the others reuse: a list someone
  edits, a day to fill in, and a month to sign and print.
- **A line that must be on every printed page** (a test mark, a name,
  "draft") goes in a table header: lay the sheet out as a table and give
  the line `display: table-header-group; break-inside: avoid`. The browser
  repeats it at the head of each page. Two other ways look right and are
  not: `position: fixed` in the page's margin missed a page, and `@page`
  margin boxes do not print in Firefox. Test the PDF, not the screen: print
  a sheet long enough for two pages, read each page's text, and count the
  pages with and without the line, since the line can push a full sheet
  onto one more. (24 Dec 2026: a shop's back office marked only the first
  page of a test account's month sheet. The method was tried in Chrome 158
  and Firefox 162, not in Safari.)
