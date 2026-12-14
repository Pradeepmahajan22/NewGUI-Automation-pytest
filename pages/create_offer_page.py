import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException, StaleElementReferenceException
from pages.base_page import BasePage
from cstore_automation.config import settings
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


def field(label):
    """Material input/textarea located by its floating label text."""
    return (By.XPATH, f"//mat-form-field[.//label[contains(normalize-space(.),'{label}')]]//input"
                      f" | //mat-form-field[.//label[contains(normalize-space(.),'{label}')]]//textarea")


def dropdown(label):
    return (By.XPATH, f"//mat-form-field[.//label[contains(normalize-space(.),'{label}')]]")


def option(text):
    return (By.XPATH, f"//mat-option[normalize-space()='{text}'] | //*[@role='option'][normalize-space()='{text}']")


class SaveRejected(AssertionError):
    """The app refused the save and showed a popup; .message holds the popup text."""


class CreateOfferPage(BasePage):
    # ---------- Page-level ----------
    SAVE_AS_DRAFT = (By.XPATH, "//button[normalize-space()='Save As Draft']")
    CLOSE = (By.XPATH, "//button[normalize-space()='Close']")
    SUBMIT = (By.XPATH, "//button[normalize-space()='Submit']")
    FINALIZE = (By.XPATH, "//button[normalize-space()='Finalize']")
    SUCCESS_OKAY = (By.XPATH, "//button[normalize-space()='Okay']")
    SUCCESS_TEXT = (By.XPATH, "//*[contains(.,'Saved Successfully')]")

    # ---------- Accordions ----------
    SEC_DISCOUNT_INFO = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Discount Information']]")
    SEC_DISCOUNT_PARAMS = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Discount Parameters']]")
    SEC_DISCOUNT_IMAGES = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Discount Images']]")
    SEC_WHO_WHERE = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Who and Where?']]")
    SEC_ADVANCE_OPTIONS = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Advance Options']]")
    SEC_RESTRICTIONS = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Restrictions']]")

    # ---------- Discount Information ----------
    TITLE = field("Title")
    INTERNAL_NAME = field("Internal Name")
    DESCRIPTION = field("Description")
    START_DATE = field("Start Date")
    END_DATE = field("End Date")
    STATUS = dropdown("Status")

    # ---------- Discount Parameters: common ----------
    # exact label match ("Type" / "Type *") so it doesn't hit "Promotion Type" etc.
    TYPE = (By.XPATH, "(//mat-form-field[.//label[normalize-space(translate(., '*', ''))='Type']]"
                      "//mat-select | //mat-form-field[.//label[normalize-space(translate(., '*', ''))='Type']])[1]")
    DISCOUNT_METHOD = dropdown("Discount Method *")      # the required one (Percent/Dollar/Fixed Price)
    PERCENT_OR_DOLLAR = dropdown("Percent or Dollar?")   # Transaction Level only
    AMOUNT = field("Amount")
    DISCOUNTED_QTY = field("Discounted QTY")   # Stackable Line Item
    WEIGHT = field("Weight")               # inside a product group (Stackable Line Item)
    REQUIRED_QTY = field("Required Qty")   # inside a product group / combo group
    TRIGGERING_ITEM_COUNT = field("Triggering Item Count")   # Buy X Get Subset, appears after triggering products are picked
    DISCOUNTED_QUANTITY = field("Discounted Quantity")   # Transaction Level, appears after products are picked
    PROMOTION_TYPE = dropdown("Promotion Type")
    MAX_REDEMPTION_PER_TXN = field("Max Redemption Per Transaction")
    HOW_MANY_DISCOUNTED = field("How many products should be discounted?")
    REDEMPTION_CAP = field("Redemption Cap")                       # Buy X Get Subset
    MAX_TOTAL_DISCOUNT_PER_TXN = field("Max Allowed Total Discount Per Txn")  # Transaction Level
    TAX_AMOUNT_ELIGIBLE = (By.XPATH, "//label[contains(.,'Tax Amount Eligible')]//input | //*[contains(.,'Tax Amount Eligible')]/preceding::input[@type='checkbox'][1]")

    # Product-style multi-select pickers (open a tree; check box; click Done)
    DISCOUNTED_PRODUCTS = (By.XPATH, "//input[@placeholder='Discounted Products']")
    TRIGGERING_PRODUCTS = (By.XPATH, "//input[@placeholder='Triggering Products']")
    EXCLUDED_PRODUCTS = (By.XPATH, "//input[@placeholder='Excluded Products']")
    APPLICABLE_PRODUCTS = (By.XPATH, "//input[@placeholder='Applicable Products']")
    FUEL_GRADES = (By.XPATH, "//input[@placeholder='Fuel Grades']")
    EXCLUDED_FUEL_GRADES = (By.XPATH, "//input[@placeholder='Excluded Fuel Grades']")
    PICKER_ALL_PRODUCTS_CHECKBOX = (By.XPATH, "//*[normalize-space()='All Products']/preceding::input[@type='checkbox'][1]")
    PICKER_DONE = (By.XPATH, "//button[.//*[normalize-space()='Done']]")

    # Cents Off Per Gallon
    CENTS_OFF_AMOUNT = field("Cents Off Per Gallon Amount")
    GALLON_LIMIT = field("Gallon Limit")

    # Stackable / Combo
    NEW_PRODUCT_GROUP = (By.XPATH, "//button[contains(normalize-space(.),'New Product Group')]")
    NEW_COMBO_PRODUCT = (By.XPATH, "//button[contains(normalize-space(.),'New Combo Product')]")

    # ---------- Helpers ----------
    def open_section(self, locator):
        self.wait_for_loader()
        # the same header text can exist more than once (hidden copies): use the displayed one
        header = self.wait.until(lambda d: next(
            (h for h in d.find_elements(*locator) if h.is_displayed()), None))
        if header.get_attribute("aria-expanded") != "true":
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", header)
            try:
                header.click()
            except ElementClickInterceptedException:
                self.driver.execute_script("arguments[0].click();", header)
            time.sleep(1)  # let the accordion animation finish

    def _visible_option(self, text):
        """First *displayed* matching option (hidden panels from earlier dropdowns may linger in the DOM)."""
        text = settings.OPTION_ALIASES.get(text, text)     # staging only (empty elsewhere)
        def finder(d):
            # is_displayed() is False for options clipped by a scrollable panel, so test
            # rendering via offsetParent instead and scroll the option into view.
            for o in d.find_elements(*option(text)):
                if d.execute_script("return arguments[0].offsetParent !== null;", o):
                    d.execute_script("arguments[0].scrollIntoView({block: 'nearest'});", o)
                    return o
            return None
        return finder

    def pick_option(self, dropdown_locator, text):
        log.info("Select option %r", text)
        # The panel doesn't always open on the first click (animations / loader): retry.
        opt = None
        for attempt in range(3):
            if attempt:
                log.warning("Dropdown panel did not open, retry %d for option %r", attempt, text)
                # close any half-open panel so the next click opens it instead of toggling it shut
                ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
                time.sleep(1)
            self.click(dropdown_locator)
            try:
                opt = WebDriverWait(self.driver, 5).until(self._visible_option(text))
                break
            except TimeoutException:
                continue
        if opt is None:
            opt = self.wait.until(self._visible_option(text))
        try:
            opt.click()
        except ElementClickInterceptedException:
            self.driver.execute_script("arguments[0].click();", opt)

    def _close_backdrops(self):
        """Dismiss a lingering calendar/select overlay (Escape) so it cannot swallow the next click."""
        import time
        from selenium.webdriver.common.action_chains import ActionChains
        from selenium.webdriver.common.keys import Keys
        # staging can also leave the calendar popup itself open (no backdrop class) over the next field
        sel = ".cdk-overlay-backdrop-showing"
        if settings.CLOSE_OVERLAYS_AFTER_DATE:
            sel += ", owl-date-time-container, .owl-dt-container"
        for _ in range(3):
            if not any(b.is_displayed() for b in self.driver.find_elements(By.CSS_SELECTOR, sel)):
                return
            ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
            time.sleep(0.5)
        # a datepicker popup ignores Escape sometimes: click its backdrop directly
        self.driver.execute_script(
            "document.querySelectorAll('.cdk-overlay-backdrop-showing').forEach(b => b.click());")
        time.sleep(0.5)
        if settings.CLOSE_OVERLAYS_AFTER_DATE and any(
                c.is_displayed() for c in self.driver.find_elements(By.CSS_SELECTOR, "owl-date-time-container, .owl-dt-container")):
            log.warning("Calendar popup still open after Escape/backdrop click: clicking the dialog title")
            self.driver.execute_script(
                "const t=document.querySelector('ngb-modal-window .modal-title, ngb-modal-window h1, ngb-modal-window h2, ngb-modal-window h3, ngb-modal-window h4');"
                "(t||document.body).click();")
            time.sleep(0.5)

    def pick_date(self, date_locator, day):
        """Click the field, then the day in the calendar (typing doesn't work)."""
        self.click(date_locator)
        self.click((By.XPATH, f"//td[not(contains(@class,'disabled'))]//*[normalize-space()='{day}'] "
                              f"| //*[contains(@class,'calendar')]//*[normalize-space()='{day}']"))
        if settings.CLOSE_OVERLAYS_AFTER_DATE:      # staging only
            log.debug("Closing leftover calendar backdrop")
            self._close_backdrops()

    # Finds the picker container (the nearest ancestor of the input that holds a tree).
    _PICKER_ROOT_JS = """
        let a = arguments[0], t = null;
        while (a && !t) { a = a.parentElement; t = a && a.querySelector('sp-treeview'); }
        return a;"""

    def pick_products(self, picker_locator, all_products=True, option_label="All Products"):
        """Open a tree picker, tick `option_label` (default 'All Products'; falls back to the
        first top-level node, e.g. 'Fuel Grades'), then press Done."""
        log.info("Pick products: %r (picker %s)", option_label, picker_locator)
        self.click(picker_locator)
        root = self.driver.execute_script(self._PICKER_ROOT_JS, self.find(picker_locator))
        if all_products:
            def find_all_cb(d):
                cbs = root.find_elements(By.CSS_SELECTOR, "mat-checkbox")
                for c in cbs:
                    if c.get_attribute("textContent").strip() == option_label:
                        return c
                # other trees (e.g. Fuel Grades) have a single top-level node: use the first
                return cbs[0] if cbs else None
            cb = WebDriverWait(self.driver, 60).until(find_all_cb)   # the tree loads slowly on QA
            if "mat-checkbox-checked" not in cb.get_attribute("class"):
                self._safe_click(cb.find_element(By.CSS_SELECTOR, "label"))
        for attempt in range(3):
            try:
                root = self.driver.execute_script(self._PICKER_ROOT_JS, self.find(picker_locator))
                done = self.wait.until(lambda d: next(
                    (b for b in root.find_elements(By.XPATH, ".//button[.//*[normalize-space()='Done']]")
                     if b.is_displayed()), None))
                self._safe_click(done)
                return
            except StaleElementReferenceException:
                if attempt == 2:
                    raise
                time.sleep(0.5)

    def _safe_click(self, el):
        """Click once the loader is gone; if something still intercepts it, wait and retry, then JS-click."""
        for attempt in range(3):
            self.wait_for_loader()
            try:
                el.click()
                return
            except ElementClickInterceptedException:
                log.warning("Click intercepted (attempt %d): %s", attempt + 1,
                            (el.text or el.tag_name)[:40])
                time.sleep(1)
        self.driver.execute_script("arguments[0].click();", el)

    # ---------- Discount Information ----------
    def fill_basic_info(self, title, internal_name, description="", start_day=None):
        self.open_section(self.SEC_DISCOUNT_INFO)
        self.type(self.TITLE, title)
        self.type(self.INTERNAL_NAME, internal_name)
        if description:
            self.type(self.DESCRIPTION, description)
        if start_day:
            self.pick_date(self.START_DATE, start_day)

    # ---------- Type-specific parameter fillers ----------
    def select_type(self, offer_type):
        self.open_section(self.SEC_DISCOUNT_PARAMS)
        self.pick_option(self.TYPE, offer_type)

    def _fill_line_item(self, d):
        self.pick_products(self.DISCOUNTED_PRODUCTS, d.get("all_products", True))
        self.pick_option(self.DISCOUNT_METHOD, d["discount_method"])   # Percent / Dollar / Fixed Price
        self.type(self.AMOUNT, d["amount"])
        if "max_redemption" in d:
            self.type(self.MAX_REDEMPTION_PER_TXN, d["max_redemption"])

    def _fill_buy_x_get_subset(self, d):
        self.pick_products(self.TRIGGERING_PRODUCTS, d.get("all_products", True))
        self.type(self.TRIGGERING_ITEM_COUNT, d.get("triggering_item_count", "1"))
        self.pick_products(self.DISCOUNTED_PRODUCTS, d.get("all_products", True))
        self.pick_option(self.DISCOUNT_METHOD, d["discount_method"])
        self.type(self.AMOUNT, d["amount"])
        if "redemption_cap" in d:
            self.type(self.REDEMPTION_CAP, d["redemption_cap"])

    def _fill_transaction_level(self, d):
        self.pick_products(self.DISCOUNTED_PRODUCTS, d.get("all_products", True))
        self.type(self.DISCOUNTED_QUANTITY, d.get("discounted_quantity", "1"))
        if d.get("tax_eligible"):
            self.click(self.TAX_AMOUNT_ELIGIBLE)
        self.pick_option(self.PERCENT_OR_DOLLAR, d["discount_method"])
        self.type(self.AMOUNT, d["amount"])
        if "max_total_discount" in d:
            self.type(self.MAX_TOTAL_DISCOUNT_PER_TXN, d["max_total_discount"])

    def _fill_cents_off_per_gallon(self, d):
        self.pick_products(self.FUEL_GRADES, d.get("all_products", True))
        self.type(self.CENTS_OFF_AMOUNT, d["amount"])
        self.type(self.GALLON_LIMIT, d["gallon_limit"])

    def _add_group(self, add_button, qty_locator, qty):
        """Add one inline group: Applicable Products + a quantity-style field
        (Weight for product groups, Required Qty for combo products)."""
        self.click(add_button)
        self.pick_products(self.APPLICABLE_PRODUCTS, True)
        self.type(qty_locator, qty)

    def _fill_stackable_line_item(self, d):
        self._add_group(self.NEW_PRODUCT_GROUP, self.WEIGHT, d.get("weight", "1"))
        self.pick_option(self.DISCOUNT_METHOD, d["discount_method"])
        self.type(self.AMOUNT, d["amount"])
        self.open_section(self.SEC_ADVANCE_OPTIONS)   # Discounted QTY (required) lives in this collapsed panel
        self.type(self.DISCOUNTED_QTY, d.get("discounted_qty", "1"))

    def _fill_combo_line_item(self, d):
        self._add_group(self.NEW_COMBO_PRODUCT, self.REQUIRED_QTY, d.get("required_qty", "1"))
        self.pick_option(self.DISCOUNT_METHOD, d["discount_method"])
        self.type(self.AMOUNT, d["amount"])

    def _fill_stackable_cpg(self, d):
        pass  # no extra parameter fields

    TYPE_HANDLERS = {
        "Line Item Discount": "_fill_line_item",
        "Individual Product Rebate": "_fill_line_item",
        "Buy X Get Subset Of X": "_fill_buy_x_get_subset",
        "Transaction Level Discount": "_fill_transaction_level",
        "Cents Off Per Gallon on Fuels": "_fill_cents_off_per_gallon",
        "Stackable Line Item Discount": "_fill_stackable_line_item",
        "Combo Line Item Discount": "_fill_combo_line_item",
        "Stackable CPG Discount (Sunoco CoBrand)": "_fill_stackable_cpg",
    }

    def fill_parameters(self, offer_type, data):
        self.select_type(offer_type)
        getattr(self, self.TYPE_HANDLERS[offer_type])(data)

    # ---------- Submit ----------
    def submit(self):
        log.info("Submit")
        self.click(self.SUBMIT)
        self.finalize()

    # Labels of fields the app flags: Angular-invalid ones plus those painted with the pink
    # "rejected" background (server-side validation does not set an invalid class).
    _INVALID_JS = (
        "const out = new Set();"
        "const lab = f => ((f.querySelector('label')||{}).textContent||f.innerText||'?').trim()"
        ".split(String.fromCharCode(10))[0];"
        "document.querySelectorAll('ngb-modal-window mat-form-field').forEach(f => {"
        " if (f.offsetParent === null) return;"
        " if (f.classList.contains('mat-form-field-invalid') || f.classList.contains('ng-invalid')) out.add(lab(f));"
        " let a = f;"
        " for (let k = 0; k < 4 && a; k++, a = a.parentElement) {"
        "  const m = getComputedStyle(a).backgroundColor.match(/[0-9]+/g);"
        "  if (m && m.length >= 3 && +m[0] > 240 && +m[1] < 240 && +m[2] < 240 && (+m[0] - +m[1]) > 10) { out.add(lab(f) + ' (red)'); break; }"
        " }"
        "});"
        "return [...out].filter(t => t && t !== '?');")

    _POPUP_JS = (
        "const vis = e => e.offsetParent !== null || getComputedStyle(e).position === 'fixed';"
        "const out = [];"
        "document.querySelectorAll('h1,h2,h3,h4,h5,div,span').forEach(h => {"
        " if (!vis(h) || h.children.length || !/^(Failure|Error|Warning)!?$/.test(h.textContent.trim())) return;"
        " let a = h; for (let k = 0; k < 4 && a.parentElement; k++) { a = a.parentElement; if (a.querySelector('button')) break; }"
        " out.push(a.innerText.replace(/\\s*Okay\\s*$/, '').trim());"
        "});"
        "document.querySelectorAll('.alert, .toast, .mat-snack-bar-container, simple-snack-bar').forEach(e => {"
        " if (vis(e) && e.innerText.trim()) out.push(e.innerText.trim()); });"
        "return [...new Set(out)].join(' | ');")

    def popup_text(self):
        """Text of a visible Failure/Warning popup or banner (e.g. 'Active CPG Currency Redemption is already present')."""
        try:
            return " ".join(self.driver.execute_script(self._POPUP_JS).split())
        except Exception:
            return ""

    def finalize(self):
        log.info("Finalize: waiting for the Review Changes dialog (up to 60s)")
        # "Review Changes" dialog loads slowly; Finalize is clickable only once the form is valid.
        try:
            WebDriverWait(self.driver, 60).until(EC.element_to_be_clickable(self.FINALIZE))
        except TimeoutException:
            invalid = self.driver.execute_script(self._INVALID_JS)
            log.error("Finalize never enabled; invalid fields: %s", invalid)
            raise AssertionError("Finalize never became enabled. Invalid/required fields in the "
                                 f"Review dialog: {invalid}")
        time.sleep(1)  # let the dialog finish rendering so the click registers
        saved = False
        for n in range(3):
            log.info("Clicking Finalize (try %d)", n + 1)
            self.click(self.FINALIZE)
            if self.is_visible(self.SUCCESS_TEXT, timeout=20):
                saved = True
                break
            # re-click only if the click did not register (button still enabled); a disabled
            # button after a click means the app rejected the offer (see invalid fields below)
            if not any(b.is_enabled() for b in self.driver.find_elements(*self.FINALIZE)):
                break
        if not saved:
            invalid = self.driver.execute_script(self._INVALID_JS)
            popup = self.popup_text()
            log.error("Not saved; popup: %r; invalid fields: %s", popup, invalid)
            if popup:
                raise SaveRejected(popup)
            raise AssertionError("Offer was not saved: 'Saved Successfully' never appeared after "
                                 f"Finalize. Invalid fields in the dialog: {invalid}")
        log.info("Saved Successfully shown; clicking Okay")
        self.click(self.SUCCESS_OKAY)

    def create_offer(self, basic, offer_type, params):
        log.info("Create offer type=%r basic=%s", offer_type, basic)
        self.fill_basic_info(**basic)
        self.fill_parameters(offer_type, params)
        self.submit()