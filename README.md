# CStore GUI Automation

Selenium + pytest UI tests for the CStore admin portal (QA environment), built with the Page Object pattern. Reports are produced with Allure and pytest-html.

## Project structure

```
cstore_automation/
├── config/settings.py        # per-environment URLs, credentials, program, timeouts
├── pages/                    # Page objects
│   ├── base_page.py          #   click/type/wait helpers (loader + overlay handling)
│   ├── login_page.py, forgot_password_dialog.py, home_page.py
│   ├── sidebar_menu.py       #   sidebar navigation (offers, promotions, rewards, View All lists)
│   ├── create_offer_page.py  #   Create Offer > Basic (8 offer types)
│   ├── wizard_offer_page.py  #   Create Offer sub-menus + Review Changes dialog helpers
│   ├── promotion_page.py     #   Create Promotion
│   ├── reward_page.py        #   Create Reward (13 types)
│   └── copy_page.py          #   Copy the first offer / promotion in a View All list
├── tests/
│   ├── test_login.py, test_forgot_password.py
│   ├── test_create_offer.py        # Basic offers   <- test_data/offers.json
│   ├── test_create_offer_menu.py   # other Create Offer sub-menus <- test_data/menu_offers.json
│   ├── test_create_promotion.py    # <- test_data/promotions.json
│   ├── test_create_reward.py       # <- test_data/rewards.json
│   └── test_copy.py                # copy offer / copy promotion
├── test_data/                # JSON test data
├── utils/                    # logger, screenshot helpers, tags (per-type markers)
├── conftest.py               # driver / logged_in fixtures, --headless --env --menu --offers --allow-prod
├── pytest.ini                # markers, reruns, pytest-html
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

Run everything from the `cstore_automation` folder. Add `--headless` to hide the browser and `--env staging` etc. to pick an environment (default `qa`; prod environments skip the create/copy tests unless `--allow-prod`).

```powershell
# Full suite with Allure results (about 45-60 minutes, creates real data on QA)
Remove-Item -Recurse -Force reports\allure-results -ErrorAction SilentlyContinue
..\.venv\Scripts\python.exe -m pytest --alluredir=reports\allure-results
allure generate reports\allure-results -o reports\allure-report --clean
allure open reports\allure-report
```

### Run by module

| Module | Command |
|---|---|
| Login / forgot password | `..\.venv\Scripts\python.exe -m pytest tests\test_login.py tests\test_forgot_password.py` |
| Offers: all (Basic + every sub-menu) | `..\.venv\Scripts\python.exe -m pytest -m "create and offer"` |
| Offers: Basic only (8 types) | `..\.venv\Scripts\python.exe -m pytest --menu basic` |
| Offers: sub-menus (Happy Hour, Flash, ...) | `..\.venv\Scripts\python.exe -m pytest --menu "Flash,Dollar Off"` |
| Promotions | `..\.venv\Scripts\python.exe -m pytest --menu promotion` |
| Rewards | `..\.venv\Scripts\python.exe -m pytest --menu reward` |
| Copy (offer + promotion) | `..\.venv\Scripts\python.exe -m pytest --menu copy` |
| Smoke only | `..\.venv\Scripts\python.exe -m pytest -m smoke` |

`--menu` takes a comma-separated list, for example `--menu "basic,promotion,reward"`. With `--menu` set, copy and reward tests run only if you name them (`copy`, `reward`); with the default `all` everything runs. Add `--alluredir=reports\allure-results` to any command to get an Allure report.

### Run by tag (pytest markers)

Every create and copy test is tagged, and tags combine with `and`, `or`, `not`:

| Tag | Meaning |
|---|---|
| `regression` | all create and copy tests |
| `create` | tests that create data (offers, promotions, rewards, copies) |
| `copy` | copy tests |
| `offer`, `promotion`, `reward` | the module |
| one per type, e.g. `line_item_discount`, `transaction_level_earn`, `currency_conversion`, `popup` | that offer/promotion/reward type |
| `smoke` | login checks |

```powershell
..\.venv\Scripts\python.exe -m pytest -m reward                          # all rewards
..\.venv\Scripts\python.exe -m pytest -m "reward and line_item_discount"    # one reward type
..\.venv\Scripts\python.exe -m pytest -m "offer and line_item_discount"     # one offer type
..\.venv\Scripts\python.exe -m pytest -m "promotion and transaction_level_earn"
..\.venv\Scripts\python.exe -m pytest -m "create and not flash"
..\.venv\Scripts\python.exe -m pytest -k "Combo"                            # by name
```

Type tags are the type name in lowercase with underscores and are registered automatically from the test data (`utils/tags.py`). `line_item_discount` exists for both offers and rewards, so combine it with `offer` or `reward`.

The create tests save real offers, promotions and rewards on QA every run. Do not run two sessions with the same QA login at once (for example a debug script during the suite): it makes both flaky.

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
..\.venv\Scripts\python.exe -m pytest --menu promotion                          # promotions only
..\.venv\Scripts\python.exe -m pytest tests\test_create_promotion.py -k "Combo"   # subset by name
```

Data format (`review` = Review Changes dialog): text string; `{"select": "Option"}`; `{"select": "*"}` first option; `{"picker": true}` (All Products) or `{"picker": "Node"}`; `{"radio": "Percent"}`; `{"button": "New Combo Product"}` clicks a button. Keys run in order, so put Type first. Creates real promotions on QA.

## Rewards (Sidebar > CStore > Rewards > Create Reward > Basic)

`tests\test_create_reward.py` + `pages\reward_page.py` + `test_data\rewards.json` (13 types). Same accordion form as the Basic offer: Reward Information (Title, Internal Name, Start Date), then Reward Parameters (Type and the fields it needs). Eligible Stores/Members are filled in the Review Changes dialog.

| Type | Key fields |
|---|---|
| Line Item Discount, Individual Product Rebate | Prompt messages, Discounted Products, Discount Method, Amount |
| Transaction Level Discount | Prompt messages, Discounted Products, Discounted Quantity, Percent or Dollar?, Amount |
| Stackable Line Item Discount | Prompt messages, New Product Group (Applicable Products + Weight), Discount Method, Amount, Discounted QTY (Advance Options) |
| Combo Line Item Discount | Prompt messages, New Combo Product (Applicable Products + Required Qty), Discount Method, Amount |
| Cents Off Per Gallon on Fuels | Prompt messages, Fuel Grades, Cents Off Per Gallon Amount, Gallon Limit |
| CPG Currency Redemption | Prompt messages, Fuel Grades, Currency (pre-filled), Gallon Limit |
| Brand Dollars Redemption | Prompt messages, Currency |
| Currency Conversion | Target Currency, Target Currency Amount |
| Partner Reward | Partner Code Type, Code |
| SMS | Message Body |
| PopUp | Message Title, Message Body, Special Rewards |
| Stackable CPG Discount (Sunoco CoBrand) | Prompt messages only |

The server also needs a link in the Review dialog: **Special Rewards** for the discount types (set in each entry's `review`), or **Redemption Levels List** for Currency Conversion (full option text, e.g. `Silver Level (Amount:50.0)`). Data format is the same as promotions plus `{"button": "New Product Group"}`.

**Known failure:** Brand Dollars Redemption cannot pass on QA until the program's Brand Dollar *Redemption Option* is set up: the app redirects to View All Rewards with "The Redemption Option setup for Brand Dollar has not been completed yet".

## Copy offer / promotion

`tests\test_copy.py` + `pages\copy_page.py`: open View All Offers (or View All Promotions), open the **first row**, click the teal Copy icon, pick a Start Date, Submit, Finalize. The copy is created with `_copy` appended to the names. It copies whichever row is first in the list, so run the create tests first if you want a specific type on top.

```
..\.venv\Scripts\python.exe -m pytest --menu copy
..\.venv\Scripts\python.exe -m pytest -m "copy and offer"
```

## Reports

```powershell
# Allure (delete reports\allure-results first for a clean report)
allure generate reports\allure-results -o reports\allure-report --clean
allure open reports\allure-report
```

A self-contained pytest-html report is also written to `reports\report.html` on every run. Every test also saves a screenshot to `reports\screenshots\passed\` or `reports\screenshots\failed\` (attached to Allure), and per-test logs go to `reports\logs\tests\`.

## Adding an offer test

Add an entry to `test_data/offers.json`:

```json
{"type": "Line Item Discount",
 "basic": {"title": "...", "internal_name": "...", "description": "...", "start_day": 8},
 "params": {"discount_method": "Percent", "amount": "10", "all_products": true}}
```

`type` must match a handler in `CreateOfferPage.TYPE_HANDLERS`. All 8 offer types are covered and have data in `offers.json`. Optional params used by some types: `discounted_quantity` (Transaction Level), `triggering_item_count` (Buy X Get Subset), `weight` and `discounted_qty` (Stackable Line Item), `required_qty` (Combo).

## Adding a reward / promotion test

Add an entry to `test_data/rewards.json` (or `promotions.json`) with the same keys as an existing entry (`type`, `fields`, optional `review`). A new type tag is registered automatically.

## Notes

- Product and fuel pickers select "All Products" (or the top-level node) by default (`all_products: true`).
- Transaction Level Discount also needs `discounted_quantity` (defaults to 1).
- `BasePage.click` waits for the page loader, retries when an overlay intercepts the click, and falls back to a JS click.


## Login mode

| Want | Add to the command |
|---|---|
| Log in for every test (default, fresh browser each time) | `--login each` |
| Log in once, reuse the browser for all tests; re-login automatically if logged out, then continue | `--login once` |

Examples: `..\.venv\Scripts\python.exe -m pytest --login once --alluredir=reports\allure-results` (whole suite),
`..\.venv\Scripts\python.exe -m pytest --login once --menu reward`.
