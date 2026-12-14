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
│   ├── redemption_level_page.py  #   Add Redemption Level
│   ├── currency_credit_page.py   #   Add Currency Credit (dialog on the View All list)
│   ├── advertisement_page.py     #   Create Advertisement (9 types, checkboxes, image upload)
│   └── copy_page.py          #   Copy the first offer / promotion in a View All list
├── tests/
│   ├── test_login.py, test_forgot_password.py
│   ├── test_create_offer.py        # Basic offers   <- test_data/offers.json
│   ├── test_create_offer_menu.py   # other Create Offer sub-menus <- test_data/menu_offers.json
│   ├── test_create_promotion.py    # <- test_data/promotions.json
│   ├── test_create_reward.py       # <- test_data/rewards.json
│   ├── test_create_redemption_level.py  # <- test_data/redemption_levels.json
│   ├── test_create_currency_credit.py   # <- test_data/currency_credits.json
│   ├── test_create_advertisement.py     # <- test_data/advertisements.json (+ test_data/images/)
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
| Redemption Levels | `..\.venv\Scripts\python.exe -m pytest --menu redemption` |
| Currency Credit | `..\.venv\Scripts\python.exe -m pytest --menu currency` |
| Advertisements | `..\.venv\Scripts\python.exe -m pytest --menu advertisement` |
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

## Redemption Levels (Sidebar > CStore > Redemption Levels > Add Redemption Level > Basic)

`tests\test_create_redemption_level.py` + `pages\redemption_level_page.py` + `test_data\redemption_levels.json` (4 cases: S&D/Points x Active/Inactive). Run with `--menu redemption` or `-m redemption_level`. One Featured Fields panel: Redemption Level Name, Status, Currency (S&D | Points), Amount. There is no Review Changes dialog: Submit saves immediately ("Saved Successfully!" then Okay). The test appends a timestamp to the name so each run creates a unique level. These levels then appear in the Reward "Redemption Levels List" (e.g. `Silver Level (Amount:50.0)`).

## Currency Credit (Sidebar > CStore > Currency Credit > View All Currency Credit > blue "+")

`tests\test_create_currency_credit.py` + `pages\currency_credit_page.py` + `test_data\currency_credits.json` (24 cases). Run with `--menu currency` or `-m currency_credit`; one group with `-k "Combination"`, `-k "Reward Type"` or `-k "Currency -"`. About 20 minutes; each run saves 24 real credits on QA.

| Group | Cases | Covers |
|---|---|---|
| `Currency - <name>` | 5 | every Loyalty Currency (S&D, Points, Cents Off Per Gallon, Brand Dollar, Entries) with one reward type (CSR Rewards) |
| `Reward Type - <name>` | 9 | every Reward Type (Birthday, CSR, Payment Registration, Promo Code, Referral Benefit, Referred Benefit, Registration, SMS Opt in, Third Party) alone, with S&D |
| `Combination - <currency> + 2 reward types` | 5 | each currency with a pair of reward types |
| `Combination - <currency> + all reward types` | 5 | each currency with all 9 reward types selected |

How it works: the list page's blue **+** opens the "Add New Currency Credit" dialog: Name, Loyalty Currency, Start Time, End Time (optional), Description, Value, Reward Type (**multi-select**, data `{"multi": [...]}`), Status, and optional applicable/excluded members. Submit saves directly ("Currency reward added successfully" then Okay); there is no Review dialog.

Quirks: Start Time is a date-and-time picker, so pick the day and then press **Set**. The Loyalty Currency dropdown stays empty (cannot be opened) if the dialog is opened too soon after the list page loads, so the page waits a few seconds first and, if filling fails, closes the dialog and retries with a fresh one. Names get a timestamp suffix so each run creates new credits. The full currency x reward-type matrix (45 cases) is not included; add rows to `currency_credits.json` for it.

## Advertisements (Sidebar > CStore > Advertisements > Create Advertisement > <type>)

`tests\test_create_advertisement.py` + `pages\advertisement_page.py` + `test_data\advertisements.json` (15 cases) + `test_data\images\` (`image-1061.jpg` from your sample images, plus generated PNGs as fallback). Run with `--menu advertisement` or `-m advertisement`; a subset with e.g. `-k "Basic"` or `-k "Kiosk"`. About 25 minutes; each run saves 15 real ads on QA.

| Group | Cases | Covers |
|---|---|---|
| `Basic - ...` | 7 | default checkboxes, all checkboxes ticked, and each extra checkbox alone |
| `<type> - all checkboxes` | 8 | Featured, Tobacco, Alcohol, Link To External Site, Kiosk, Marketing, Dover, News, each with every checkbox ticked |

**Checkboxes** (data key `checks`): *Featured* and *Age Verification Required* under Featured Fields; *KIOSK Ad?*, *Age Restricted*, *Marketing Ad* and *Sweep Stakes* under **Advance Options** (collapsed on Basic, open on the other types; the page opens it). Some are on by default depending on the type (Featured on Basic/Featured, KIOSK on Kiosk, Marketing Ad on Marketing/Dover); ticking skips boxes that are already on. **News has no Featured checkbox**, so its case ticks the other five only.

Flow: fill Title, Start Date, Description (Tobacco, Alcohol and News have no Description; Link To External Site also needs a URL), tick the boxes, Submit, then in the **Review Changes** dialog upload the mandatory primary image and press Finalize. The primary image is `test_data\images\image-1061.jpg` (copied from `C:\Users\pradeep.mahajan_info\Desktop\Sample images`); set `CSTORE_IMAGE_DIR` in `.env` to use another folder (the file name stays `image-1061.jpg`). The app only accepts images whose height is about 61% of the width (1080x660 ratio): of your 28 samples only `image-1061.jpg` (1280x791) fits; the rest are rejected. Quirks: clicking a checkbox's label does not tick it (click the box, or the input); Finalize stays disabled until the primary image (1080x660, marked "Mandatory Image") is uploaded: click the *No Image* tile, send the PNG to the hidden `input[type=file]`, press the blue **Upload** button; the dialog renders slowly, so the page waits for its Images section before deciding. The secondary image (295x458) is optional and not used by default.
