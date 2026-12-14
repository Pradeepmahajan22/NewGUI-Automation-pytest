import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.wizard_offer_page import WizardOfferPage
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class CurrencyCreditPage(WizardOfferPage):
    """CStore > Currency Credit > View All Currency Credit > blue '+' ('Add New Currency Credit' dialog).

    Fields: Name, Loyalty Currency (S&D | Points | Cents Off Per Gallon | Brand Dollar | Entries),
    Start Time (date + time picker: pick the day, then press Set), End Time, Description, Value,
    Reward Type (MULTI-select), Status (Active | Inactive), applicable/excluded members (optional).
    Submit saves straight away: 'Currency reward added successfully' + Okay (no Review dialog).

    Field specs: text | {"select": "X"} | {"multi": ["A", "B"]} | day-of-month number for Start/End Time.
    """
    ADD_BUTTON = (By.CSS_SELECTOR, "button.btn-primary")
    DIALOG_TITLE = (By.XPATH, "//*[normalize-space()='Add New Currency Credit']")
    ADDED_TEXT = (By.XPATH, "//*[contains(.,'added successfully')]")
    SET_BUTTON = (By.XPATH, "//button[.//*[normalize-space()='Set'] or normalize-space()='Set']")

    LIST_SETTLE = 6
    CLOSE_BUTTON = (By.XPATH, "//button[normalize-space()='Close']")

    def open_add_dialog(self):
        """On the Currency Credits list: press the blue '+' and wait for the dialog."""
        # The dialog's dropdown options come from data the list page loads: if '+' is pressed before the
        # list rows are shown, Loyalty Currency stays empty and its panel never opens. Wait for the rows.
        WebDriverWait(self.driver, 60).until(lambda d: any(
            r.is_displayed() for r in d.find_elements(By.CSS_SELECTOR, "tbody tr, mat-row, tr.mat-row")))
        self.wait_for_loader()
        time.sleep(self.LIST_SETTLE)     # the lookups finish a few seconds after the rows appear
        btn = WebDriverWait(self.driver, 60).until(lambda d: next(
            (b for b in d.find_elements(*self.ADD_BUTTON) if b.is_displayed()), None))
        self.driver.execute_script("arguments[0].click();", btn)
        self.wait.until(lambda d: any(e.is_displayed() for e in d.find_elements(*self.DIALOG_TITLE)))
        log.info("Add New Currency Credit dialog open")

    def _pick_datetime(self, label, day):
        inp = self._visible_form_field(label).find_element(By.CSS_SELECTOR, "input")
        self.wait_for_loader()
        self._safe_click(inp)
        cell = self.wait.until(lambda d: next(
            (e for e in d.find_elements(By.XPATH,
             f"//td[not(contains(@class,'disabled'))]//*[normalize-space()='{day}']") if e.is_displayed()), None))
        self._safe_click(cell)
        setb = self.wait.until(lambda d: next((b for b in d.find_elements(*self.SET_BUTTON) if b.is_displayed()), None))
        self._safe_click(setb)
        self._wait_overlays_gone()
        log.info("%s set to %r", label, inp.get_attribute("value"))

    def _multi_select(self, label, values):
        """Open a multi-select, tick each value, close the panel."""
        for attempt in range(3):
            self.wait_for_loader()
            ff = self._visible_form_field(label)
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", ff)
            self._close_backdrops()
            self._safe_click(ff)
            try:
                WebDriverWait(self.driver, 8).until(self._visible_option(values[0]))
                break
            except Exception:
                log.warning("Multi-select %r did not open (attempt %d)", label, attempt + 1)
        for v in values:
            opt = self.wait.until(self._visible_option(v))
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'nearest'});", opt)
            self._safe_click(opt)
        self._close_backdrops()
        self._wait_overlays_gone()
        shown = self._visible_form_field(label).text
        log.info("%s now shows: %s", label, shown.replace("\n", " "))

    def fill_field(self, label, spec):
        if label.startswith(("Start Time", "End Time")):
            log.info("Fill %r = day %s", label, spec)
            self._pick_datetime(label, spec)
        elif isinstance(spec, dict) and "multi" in spec:
            log.info("Fill %r = %s", label, spec["multi"])
            self._multi_select(label, spec["multi"])
        else:
            super().fill_field(label, spec)

    def _close_dialog(self):
        try:
            self.click(self.CLOSE_BUTTON)
            self.wait.until(lambda d: not any(e.is_displayed() for e in d.find_elements(*self.DIALOG_TITLE)))
        except Exception:
            log.warning("Could not close the dialog cleanly")

    def create_credit(self, fields):
        log.info("Create currency credit: %s", fields)
        first = next(iter(fields))
        for attempt in range(3):
            self.open_add_dialog()
            WebDriverWait(self.driver, 60).until(
                lambda d: any(f.is_displayed() for f in d.find_elements(By.XPATH, self._form_field_xpath(first))))
            try:
                self.fill_fields(fields)
                break
            except Exception as e:
                # an empty Loyalty Currency list (lookups not loaded yet) leaves the dropdown unopenable:
                # close the dialog and open a fresh one
                if attempt == 2:
                    raise
                log.warning("Form fill failed (%s): closing the dialog and trying again", type(e).__name__)
                self._close_dialog()
                time.sleep(3)
        time.sleep(1)
        submit = (By.XPATH, "//button[normalize-space()='Submit']")
        WebDriverWait(self.driver, 45).until(EC.element_to_be_clickable(submit))
        self.click(submit)
        if not self.is_visible(self.ADDED_TEXT, timeout=60):
            raise AssertionError("Currency credit was not saved: no 'added successfully' message. "
                                 f"Popup text: {self.popup_text()!r}")
        log.info("Added successfully; clicking Okay")
        self.click(self.SUCCESS_OKAY)
