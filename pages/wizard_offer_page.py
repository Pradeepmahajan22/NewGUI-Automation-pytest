from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from pages.create_offer_page import CreateOfferPage
from cstore_automation.config import settings
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class WizardOfferPage(CreateOfferPage):
    """Quick-create 'wizard' forms under Sidebar > CStore > Offers > Create Offer
    (Happy Hour, Flash, Transaction, Free Item, Fixed Price, Dollar Off, Percent Off,
    Cents Off Per Gallon, Buy X Get Subset of X).

    Only the 'Featured Fields' section is open; the other sections stay locked, and
    Submit enables once the required featured fields are filled. Submit/Finalize
    reuses CreateOfferPage.submit().

    Fields are data driven (see test_data/menu_offers.json):
        "Internal Name": "text"                    -> typed into the field
        "Percent or Dollar?": {"select": "Percent"} -> choose a dropdown option
        "Fuel Grades": {"picker": true}            -> tick 'All' in a tree picker
    """

    # ---------- generic, label-based locators (exact label, ignoring the '*') ----------
    @staticmethod
    def _form_field_xpath(label):
        return (f"//mat-form-field[.//label[normalize-space(translate(., '*', ''))='{label}']]")

    def _visible_form_field(self, label):
        xp = self._form_field_xpath(label)
        return WebDriverWait(self.driver, 30).until(lambda d: next(
            (f for f in d.find_elements(By.XPATH, xp) if f.is_displayed()), None))

    # ---------- field fillers ----------
    def _type_field(self, label, value):
        el = self._visible_form_field(label).find_element(By.CSS_SELECTOR, "input,textarea")
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        el.clear()
        el.send_keys(value)

    def _select_field(self, label, text):
        from selenium.webdriver.common.action_chains import ActionChains
        from selenium.webdriver.common.keys import Keys
        import time
        opt = None
        for attempt in range(3):
            if attempt:
                ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
                time.sleep(1)
            self.wait_for_loader()
            ff = self._visible_form_field(label)
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", ff)
            self._safe_click(ff)
            try:
                from selenium.webdriver.support.ui import WebDriverWait
                opt = WebDriverWait(self.driver, 5).until(self._visible_option(text))
                break
            except TimeoutException:
                continue
        if opt is None:
            opt = self.wait.until(self._visible_option(text))
        self._safe_click(opt)

    def _picker_field(self, placeholder, option_label="All Products", scope=""):
        xp = f"{scope}//input[@placeholder='{placeholder}']"
        # the same picker can exist hidden (locked sections) before the visible one: index the visible one
        pos = WebDriverWait(self.driver, 60).until(lambda d: next(
            (i for i, e in enumerate(d.find_elements(By.XPATH, xp), 1) if e.is_displayed()), None))
        self.pick_products((By.XPATH, f"({xp})[{pos}]"), True, option_label)

    def fill_field(self, label, spec):
        log.info("Fill %r = %s", label, spec)
        if isinstance(spec, dict) and "select" in spec:
            self._select_field(label, spec["select"])
        elif isinstance(spec, dict) and spec.get("picker"):
            self._picker_field(label, "All Products" if spec["picker"] is True else spec["picker"])
        else:
            self._type_field(label, str(spec))

    def fill_fields(self, fields):
        # a field can depend on an earlier one (dropdowns reveal inputs), so keep dict order
        for label, spec in fields.items():
            self.fill_field(label, spec)

    # ---------- Review Changes dialog ----------
    # Submit opens a modal containing the whole form; the sections that were locked in the
    # wizard (Key Fields, Eligibility) must be completed there before Finalize is enabled.
    MODAL = "//ngb-modal-window"
    DEFAULT_REVIEW = {
        "Title": "Auto Menu Offer",
        "Start Date(mm/dd/yyyy)": 28,
        "Eligible Stores": {"picker": "All Stores"},
        "Eligible Members": {"picker": "All Customers"},
    }

    def _modal_field(self, label):
        xp = self.MODAL + self._form_field_xpath(label)
        # the review dialog renders slowly, so allow up to 60 s for its fields
        return WebDriverWait(self.driver, 60).until(lambda d: next(
            (f for f in d.find_elements(By.XPATH, xp) if f.is_displayed()), None))

    def _review_fill(self, label, spec):
        import time
        log.info("Review dialog: %r = %s", label, spec)
        if isinstance(spec, dict) and spec.get("picker"):
            self._picker_field(label, "All Products" if spec["picker"] is True else spec["picker"],
                               scope=self.MODAL)
        elif label.startswith("Start Date") or label.startswith("End Date"):
            field_el = self._modal_field(label).find_element(By.CSS_SELECTOR, "input")
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", field_el)
            field_el.click()
            day = self.wait.until(lambda d: next(
                (e for e in d.find_elements(By.XPATH,
                 f"//td[not(contains(@class,'disabled'))]//*[normalize-space()='{spec}']")
                 if e.is_displayed()), None))
            self._safe_click(day)
            self._wait_overlays_gone()
            if settings.CLOSE_OVERLAYS_AFTER_DATE:      # staging only
                self._close_backdrops()
        elif isinstance(spec, dict) and "radio" in spec:
            radio = self.wait.until(lambda d: next(
                (r for r in d.find_elements(By.XPATH,
                 f"{self.MODAL}//label[input[@type='radio']][normalize-space()='{spec['radio']}']") if r.is_displayed()), None))
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", radio)
            self._safe_click(radio)
        elif isinstance(spec, dict) and "button" in spec:
            btn = self.wait.until(lambda d: next((b for b in d.find_elements(
                By.XPATH, f"{self.MODAL}//button[contains(normalize-space(.),'{spec['button']}')]")
                if b.is_displayed()), None))
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
            self._safe_click(btn)
        elif isinstance(spec, dict) and spec.get("select") == "*":
            self._modal_select_first(label)          # "*" = whichever option is listed first
        elif isinstance(spec, dict) and "select" in spec:
            opt = None
            for attempt in range(4):
                # the panel sometimes does not open (loader / animation): close and reopen it
                ff = self._modal_field(label)
                self._close_backdrops()
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", ff)
                self._safe_click(ff)
                try:
                    opt = WebDriverWait(self.driver, 10).until(self._visible_option(spec["select"]))
                    break
                except TimeoutException:
                    log.warning("Select %r: option %r not shown (attempt %d), reopening",
                                label, spec["select"], attempt + 1)
            if opt is None:
                raise AssertionError(f"Option {spec['select']!r} never appeared for {label!r}")
            self._safe_click(opt)
            self._wait_overlays_gone()
        else:
            el = self._modal_field(label).find_element(By.CSS_SELECTOR, "input,textarea")
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
            el.clear()
            el.send_keys(str(spec))

    def _wait_overlays_gone(self):
        """Calendar / select panels leave a transparent backdrop that swallows clicks."""
        import time
        time.sleep(0.5)
        try:
            WebDriverWait(self.driver, 5).until(lambda d: not any(
                b.is_displayed() for b in d.find_elements(By.CSS_SELECTOR, ".cdk-overlay-backdrop-showing")))
        except TimeoutException:
            from selenium.webdriver.common.action_chains import ActionChains
            from selenium.webdriver.common.keys import Keys
            ActionChains(self.driver).send_keys(Keys.ESCAPE).perform()
            time.sleep(0.5)

    # Required fields still empty in the review dialog (starred labels). Pickers are filled when
    # they show a chip whose text ends in 'cancel'.
    _NEEDS_JS = r"""
        const m = document.querySelector('ngb-modal-window');
        const nl = String.fromCharCode(10);
        for (const f of m.querySelectorAll('mat-form-field')) {
          if (f.offsetParent === null) continue;
          const lab = ((f.querySelector('label') || {}).textContent || '').trim();
          if (!lab.includes('*')) continue;
          const pick = f.querySelector('input[placeholder]:not([placeholder^="Type at least"])');
          const sel = f.querySelector('mat-select');
          const inp = f.querySelector('input,textarea');
          if (pick) {
            const filled = [...f.querySelectorAll('*')].some(e => e.children.length === 0 && /cancel$/.test(e.textContent.trim()));
            if (!filled) return {kind: 'picker', label: lab.replace('*','').trim(), ph: pick.placeholder};
          } else if (sel) {
            if (!(f.querySelector('.mat-select-value-text'))) return {kind: 'select', label: lab.replace('*','').trim()};
          } else if (inp && !inp.value) {
            return {kind: 'text', label: lab.replace('*','').trim()};
          }
        }
        return null;"""

    def _autofill_review(self, max_rounds=12):
        """Fill any required (starred) field the data did not cover, so Finalize can enable.
        Values are generic placeholders (see below); put specifics in the test data instead."""
        import time
        done = set()
        idle = 0
        for _ in range(max_rounds + 10):
            if any(b.is_enabled() for b in self.driver.find_elements(*self.FINALIZE)):
                return
            need = self.driver.execute_script(self._NEEDS_JS)
            if not need:
                # the dialog renders slowly: a required field may not exist yet, so look again
                idle += 1
                if idle > 8:
                    return
                time.sleep(2)
                continue
            key = (need["kind"], need["label"])
            log.info("Autofill required field %s", key)
            if key in done:
                log.error("Autofill could not fill %s", key)
                raise AssertionError(f"Review dialog field {need['label']!r} could not be filled automatically")
            done.add(key)
            label = need["label"]
            if need["kind"] == "picker":
                ph = need["ph"]
                opt = ("All Stores" if "Store" in ph else
                       "All Customers" if "Member" in ph else "All Products")
                self._picker_field(ph, opt, scope=self.MODAL)
            elif need["kind"] == "select":
                self._modal_select_first(label)
            else:
                if label.startswith(("Start Date", "End Date")):
                    self._review_fill(label, 28)
                else:
                    self._review_fill(label, "5")
            time.sleep(0.5)

    def _modal_select_first(self, label):
        import time
        from selenium.common.exceptions import StaleElementReferenceException
        for attempt in range(3):
            try:
                ff = self._modal_field(label)
                self._close_backdrops()
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", ff)
                self._safe_click(ff)
                break
            except StaleElementReferenceException:     # the dialog re-rendered under us: find the field again
                log.warning("Select %r went stale (attempt %d), retrying", label, attempt + 1)
                if attempt == 2:
                    raise
                time.sleep(1)
        try:
            opts = WebDriverWait(self.driver, 10).until(lambda d: [
                o for o in d.find_elements(By.CSS_SELECTOR, "mat-option")
                if d.execute_script("return arguments[0].offsetParent !== null;", o)] or None)
        except TimeoutException:
            if not settings.SKIP_SELECT_WITHOUT_OPTIONS:      # staging only
                raise
            log.warning("Select %r has no options on %s: skipping it", label, settings.ENV)
            self._close_backdrops()     # only acts if a panel is open; a bare Escape would close the whole dialog
            return
        self.wait_for_loader()
        self._safe_click(opts[0])
        self._wait_overlays_gone()

    def submit_with_review(self, review=None):
        spec = {**self.DEFAULT_REVIEW, **(review or {})}
        log.info("Submit; review data: %s", spec)
        # Submit enables a moment after the last featured field is accepted
        WebDriverWait(self.driver, 45).until(EC.element_to_be_clickable(self.SUBMIT))
        self.click(self.SUBMIT)
        self.wait.until(lambda d: any(m.is_displayed() for m in d.find_elements(By.XPATH, self.MODAL)))
        log.info("Review Changes dialog open")
        for label, value in spec.items():
            self._review_fill(label, value)
        self._autofill_review()
        self.finalize()

    def create_offer(self, fields, review=None):
        # the wizard form loads slowly after the menu click: wait for the first field
        first = next(iter(fields))
        log.info("Create offer: waiting for first field %r", first)
        WebDriverWait(self.driver, 60).until(
            lambda d: any(f.is_displayed() for f in d.find_elements(By.XPATH, self._form_field_xpath(first))))
        self.fill_fields(fields)
        self.submit_with_review(review)
