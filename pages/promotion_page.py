from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from pages.wizard_offer_page import WizardOfferPage
from cstore_automation.config import settings
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class PromotionPage(WizardOfferPage):
    """CStore > Promotions > Create Promotion > Basic ('Add Promotion' page).

    Same Angular form family as the offer wizard: Title/Internal Name/Start Date on the page,
    Submit opens the 'Review Changes' dialog, Finalize saves.
    """

    # the Review dialog of a promotion has its own fields; anything required is auto-filled
    DEFAULT_REVIEW = {
        "Eligible Stores": {"picker": "All Stores"},
        "Eligible Members": {"picker": "All Customers"},
    }

    def _pick_start_day(self, label, day):
        field_el = self._visible_form_field(label).find_element(By.CSS_SELECTOR, "input")
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", field_el)
        self.wait_for_loader()
        self._safe_click(field_el)
        cell = self.wait.until(lambda d: next(
            (e for e in d.find_elements(By.XPATH,
             f"//td[not(contains(@class,'disabled'))]//*[normalize-space()='{day}']") if e.is_displayed()), None))
        self._safe_click(cell)
        self._wait_overlays_gone()
        if settings.CLOSE_OVERLAYS_AFTER_DATE:      # staging only
            self._close_backdrops()

    def create_promotion(self, fields, review=None):
        first = next(iter(fields))
        log.info("Create promotion: fields=%s review=%s", fields, review)
        WebDriverWait(self.driver, 60).until(
            lambda d: any(f.is_displayed() for f in d.find_elements(By.XPATH, self._form_field_xpath(first))))
        for label, spec in fields.items():
            if label.startswith(("Start Date", "End Date")):
                self._pick_start_day(label, spec)
            else:
                self.fill_field(label, spec)
        self.submit_with_review(review)

    _EXPAND_JS = """
        const m = document.querySelector('ngb-modal-window');
        if (!m) return 0;
        let n = 0;
        for (const h of m.querySelectorAll('mat-expansion-panel-header[aria-expanded=false]')) {
          if (h.offsetParent !== null) { h.click(); n++; }
        }
        return n;"""

    def _expand_modal_panels(self):
        """Pickers such as Eligible Stores sit in collapsed panels of the Review dialog
        (visibility:hidden until opened); open them all (two passes for nested panels)."""
        import time
        for _ in range(2):
            if self.driver.execute_script(self._EXPAND_JS):
                time.sleep(1)

    def _picker_field(self, placeholder, option_label="All Products", scope=""):
        if scope:
            WebDriverWait(self.driver, 60).until(
                lambda d: d.find_elements(By.XPATH, f"{scope}//input[@placeholder='{placeholder}']"))
            self._expand_modal_panels()
        super()._picker_field(placeholder, option_label, scope)
