# Program Shelf

[Search Canadian business support programs](https://coolcode.ca/programshelf/) by topic or organization, read published descriptions in English or French, and compare dated editions of Innovation, Science and Economic Development Canada’s Business Benefits Finder.

<!-- coolcode:guide -->
Choose Develop a product, then Tax credits. Try the SR&ED shortcut or search for RS&DE in French to find the federal research incentive and related mentions. Scan titles and organizations, open the promising listings and print a shortlist across searches. Check current eligibility and deadlines with each provider.
<!-- /coolcode:guide -->

## What a listing means

The July 2025 workbook contains 1,616 listings and 671 distinct English organization labels. The November 2023 workbook contains 1,656 listings. ISED supplies bilingual program titles, short and long descriptions, organization names and optional links. A saved result counts workbook rows whose English title contains the stated term. The main search can also match French titles, either description and either organization name. Multiple keyword terms must all match. Provider and keyword filters can be combined.

The edition describes what ISED recorded at that time. Contact the named provider for current application dates, eligibility, amounts and service boundaries. The workbook does not include structured intake status, geography or support-type fields. Some names or links change over time. When available only in the other language, the issuer link identifies that language. When both links are missing, the record shows that explicitly. The official workbook remains downloadable.

[Hiring and wage support](https://coolcode.ca/programshelf/?goal=hire&help=wages) and [equipment loans](https://coolcode.ca/programshelf/?goal=equipment&help=loans) are starting points. Goal and help filters look for English word beginnings in names and short summaries. You can include full descriptions for wider coverage. These are clues and can include exclusions. Listings may appear under several kinds of help. The counts beside each kind include all other active filters. Matches in titles rank higher, with the original directory order breaking ties. The organization, language, directory date and optional title filters sit under the search box. Only fixed selections appear in the page address.

Visitors can read the [export directory](https://coolcode.ca/programshelf/results/export-programs/) and [apprenticeship support directory](https://coolcode.ca/programshelf/results/apprenticeship-support/) without JavaScript. To research disclosed grants and contributions, use [Grant Trail](https://coolcode.ca/granttrail/).

## Data and privacy

Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Source: [ISED Business Benefits Finder](https://open.canada.ca/data/en/dataset/4e75337e-70d0-4ed7-92d1-3b85192ec6b1). CoolCode independently formats the data. The source does not endorse this application.

The shortlist uses page memory only. Reloading clears it. Print while it is open to keep the dated listings and provider links. The organization suggestions narrow with the other filters. SR&ED, SRED and SR and ED also match the full English program name. The site loads one saved edition at a time. Searches and language choices stay in the browser. The public status file records the successful source check, edition names, source workbook URLs, SHA-256 checksums and listing counts. Source dates are independent of the check time.

## Run, refresh and publish

Build and test with Python 3.12+ and Node 22+. The ordinary build uses checked-in snapshots and does not need openpyxl or network access.

```sh
python3 -m unittest discover -s tests -v
node --test tests/*.test.mjs
python3 scripts/build.py
python3 -m http.server --directory dist 8000
```

For the browser tests, install `tests/browser-requirements.txt` and Chromium with `python3 -m playwright install chromium`, build, then run `python3 tests/browser_smoke.py`. Optional `CHROMIUM_PATH` selects a locally installed binary. GitHub Pages builds and tests pushes and pull requests, then publishes successful main builds using Pages with GitHub Actions.

To collect new source editions, install `openpyxl==3.1.5` and run `python3 scripts/refresh.py`, then test and build. Commit the verified `web/data/` output to main. GitHub Actions also checks Tuesdays at 09:23 UTC or on manual dispatch via `refresh.yml`. The workflow dispatches Pages after saving the validated snapshot. The schedule guard is separate. No credentials are required for ISED.

## Expand or customize

Edit the `goals` and `support` lists in `config.json` to change the buttons and menu. Give each item a distinct slug across both lists, a label, English phrases and a short note. Keep existing slugs stable for shared links. Edit `topics` to add a saved search with a unique slug, English title substring, visitor question and interpretation. Run the build and visit its route under `results/`. Add a selected featured example to the tool manifest and hub catalogue when appropriate. Use `start_edition` to bring in earlier compatible workbooks from the same source. The importer discovers newly named, dated XLSX editions, checks the headers, bilingual records, licence and links, and retains captured editions. Review a new layout or large drop in an existing edition before publishing. The source workbook is credited in every generated view.
