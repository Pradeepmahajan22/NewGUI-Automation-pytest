# CStore GUI Automation

Selenium + pytest UI tests for the CStore admin portal (QA environment), built with the Page Object pattern. Reports are produced with Allure and pytest-html.

## Project structure

```
cstore_automation/
├── config/settings.py        # URLs, timeout, credentials, program name
├── pages/                    # Page objects
│   ├── base_page.py          #   click/type/wait helpers (loader + overlay handling)
│   ├── login_page.py
│   ├── forgot_password_dialog.py
│   ├── home_page.py
│   ├── sidebar_menu.py
│   └── create_offer_page.py  #   Create Offer form (all offer types)
├── tests/
│   ├── test_login.py
│   ├── test_forgot_password.py
│   └── test_create_offer.py  # data-driven from test_data/offers.json
├── test_data/                # login_data.json, offers.json
├── utils/                    # logger, screenshot helpers
├── conftest.py               # driver and logged_in fixtures, --headless option
├── pytest.ini
└── requirements.txt
```

## Setup

Requires Python 3.10+, Google Chrome, and Node.js (only for the Allure CLI).

```powershell
cd cstore_automation
python -m venv ..\.venv
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm install -g allure-commandline
```

## Configuration

- `config/settings.py` holds `BASE_URL`, `HOME_URL` and `TIMEOUT`. Credentials are read from `.env`.
- The program selected after login is set per environment in `.env` as `CSTORE_<ENV>_PROGRAM` (for example `CSTORE_QA_PROGRAM`); there is no default.
- Create `.env` from `.env.example` and set `CSTORE_<ENV>_USERNAME`, `CSTORE_<ENV>_PASSWORD` and `CSTORE_<ENV>_PROGRAM` for each environment you run (for example `CSTORE_QA_USERNAME`). There are no shared defaults. `.env` is git-ignored.

## Running the tests

Run from the `cstore_automation` folder:

```powershell
# Full suite (visible browser) with Allure results
..\.venv\Scripts\python.exe -m pytest --alluredir=reports\allure-results

# Headless
..\.venv\Scripts\python.exe -m pytest --headless --alluredir=reports\allure-results

# One file, or tests matching a name
..\.venv\Scripts\python.exe -m pytest tests\test_create_offer.py
..\.venv\Scripts\python.exe -m pytest -k "Transaction"
```

The full suite takes about 5 minutes. The create-offer tests save real offers on QA each run.

## Running selected offer types

The whole offer module is `tests\test_create_offer.py`. Use `--offers` to choose types (default `all`):

```powershell
# whole offer module, all 8 types
..\.venv\Scripts\python.exe -m pytest tests\test_create_offer.py --alluredir=reports\allure-results

# only Line Item
..\.venv\Scripts\python.exe -m pytest tests\test_create_offer.py --offers "Line Item Discount"

# Line Item + Transaction Level
..\.venv\Scripts\python.exe -m pytest tests\test_create_offer.py --offers "Line Item Discount,Transaction Level Discount"

# partial names work when they match nothing exactly, e.g. "cents" or "combo"
..\.venv\Scripts\python.exe -m pytest tests\test_create_offer.py --offers "cents,combo"
```

Names are matched exactly first (so "Line Item Discount" does not also pull in Stackable or Combo Line Item), then by case-insensitive substring. Available names: Line Item Discount, Transaction Level Discount, Cents Off Per Gallon on Fuels, Individual Product Rebate, Buy X Get Subset Of X, Stackable CPG Discount (Sunoco CoBrand), Stackable Line Item Discount, Combo Line Item Discount. `--offers` only filters offer tests; omit the file path to also run login and forgot-password.

## Running the sidebar menu offers (Create Offer sub-menus)

`tests\test_create_offer_menu.py` covers Sidebar > CStore > Offers > Create Offer > each sub-menu (Happy Hour, Flash, Transaction, Free Item, Fixed Price, Dollar Off, Percent Off, Cents Off Per Gallon, Buy X Get Subset of X), driven by `test_data\menu_offers.json`. "Basic" is the existing `test_create_offer.py`. Use `--menu` (default `all`):

```
..\.venv\Scripts\python.exe -m pytest --menu "Flash,Dollar Off"      # only these sub-menus
..\.venv\Scripts\python.exe -m pytest --menu basic --offers "Line Item Discount"
```

Each entry has `fields` (the Featured Fields on the page) and optional `review` (extra fields in the "Review Changes" dialog). Field values: text string, `{"select": "..."}`, `{"picker": true}` (All Products / All Customers) or `{"picker": "Node Name"}`, `{"radio": "Percent"}`. Title, Start Date, Eligible Stores/Members are filled by default and any other empty required field is auto-filled. Failure screenshots go to `reports\screenshots\` and are attached to Allure. Every run creates real drafts/offers on QA.

## Promotions (Sidebar > CStore > Promotions > Create Promotion > Basic)

`tests\test_create_promotion.py` + `pages\promotion_page.py` + `test_data\promotions.json` (18 cases). Basic is the only promotion menu item; the promotion **Type** is chosen in the "Promotion Parameters" section of the Review Changes dialog and decides which fields are needed:

| Type | Extra fields |
|---|---|
| Transaction Level Earn | Currency, Targeted Products, Earn Per Dollar, Earn Per Transaction |
| Line Item Earn | Targeted Products, Currency, Earn Method (Quantity / Dollar), Amount |
| Line Item Instant Reward | Targeted Products, Instant Rewards, Quantity Required for Elligibility |
| Combo Line Item Promotion | Triggering Products, Earn Method (Earn Per Eligible Combo / Earn Per Eligible Dollar), Amount, Currency, **New Combo Product (+)** group: Applicable Products + Required Qty |
| Combo Line Item Instant Reward | Triggering Products, Instant Rewards, New Combo Product group |
| Referee Benefit Line Item Earn | Targeted Products, Referral Benefit Currency Credits, Referral Benefit Offers (Rewards has no options on QA) |

Currency covers all five values (S&D, Points, Cents Off Per Gallon, Brand Dollar, Entries); Earn Method values are paired round-robin with them so each is used.

```
..\.venv\Scripts\python.exe -m pytest tests\test_create_promotion.py              # visible browser
..\.venv\Scripts\python.exe -m pytest --menu promotion --headless                 # via --menu
..\.venv\Scripts\python.exe -m pytest tests\test_create_promotion.py -k "Combo"   # subset by name
```

Data format (`review` = Review Changes dialog): text string; `{"select": "Option"}`; `{"select": "*"}` first option; `{"picker": true}` (All Products) or `{"picker": "Node"}`; `{"radio": "Percent"}`; `{"button": "New Combo Product"}` clicks a button. Keys run in order, so put Type first. Do not run two sessions with the QA account at once (e.g. a debug script during the suite): it makes both flaky. Creates real promotions on QA.

## Reports

```powershell
# Allure (delete reports\allure-results first for a clean report)
allure generate reports\allure-results -o reports\allure-report --clean
allure open reports\allure-report
```

A self-contained pytest-html report is also written to `reports\report.html` on every run.

## Adding an offer test

Add an entry to `test_data/offers.json`:

```json
{"type": "Line Item Discount",
 "basic": {"title": "...", "internal_name": "...", "description": "...", "start_day": 8},
 "params": {"discount_method": "Percent", "amount": "10", "all_products": true}}
```

`type` must match a handler in `CreateOfferPage.TYPE_HANDLERS`. All 8 offer types are covered and have data in `offers.json`. Optional params used by some types: `discounted_quantity` (Transaction Level), `triggering_item_count` (Buy X Get Subset), `weight` and `discounted_qty` (Stackable Line Item), `required_qty` (Combo).

## Notes

- Product and fuel pickers select "All Products" (or the top-level node) by default (`all_products: true`).
- Transaction Level Discount also needs `discounted_quantity` (defaults to 1).
- `BasePage.click` waits for the page loader, retries when an overlay intercepts the click, and falls back to a JS click.
