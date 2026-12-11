import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from pages.promotion_page import PromotionPage
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class RewardPage(PromotionPage):
    """CStore > Rewards > Create Reward > Basic ('Add Reward').

    Same accordion form as the Basic offer: Reward Information (Title, Internal Name, Start Date) and
    Reward Parameters (Type + type specific fields; opening it collapses Reward Information).
    Submit opens the Review Changes dialog (Eligible Stores/Members filled there), then Finalize.

    Field specs: text | {"select": "X"} | {"select": "*"} (first option) | {"picker": true|"Node"} |
    {"button": "New Product Group"}. Keys run in order, so Type comes first.
    """
    SEC_REWARD_INFO = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Reward Information']]")
    SEC_REWARD_PARAMS = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Reward Parameters']]")

    def _select_first(self, label):
        current = self._visible_form_field(label).find_elements(By.CSS_SELECTOR, ".mat-select-value-text")
        if current and current[0].text.strip():       # some selects (e.g. Currency) come pre-filled
            log.info("Select %r already has %r: keeping it", label, current[0].text.strip())
            return
        for attempt in range(3):
            self.wait_for_loader()
            ff = self._visible_form_field(label)
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", ff)
            self._close_backdrops()
            self._safe_click(ff)
            try:
                opts = WebDriverWait(self.driver, 8).until(lambda d: [
                    o for o in d.find_elements(By.CSS_SELECTOR, "mat-option")
                    if d.execute_script("return arguments[0].offsetParent !== null;", o)] or None)
            except Exception:
                log.warning("Select %r: no options shown (attempt %d)", label, attempt + 1)
                self._close_backdrops()
                continue
            log.info("Select %r: picking %r", label, opts[0].text)
            self._safe_click(opts[0])
            try:
                self._wait_overlays_gone()
            except Exception:
                log.warning("Overlay wait after selecting %r failed; the option is already picked", label)
            return
        raise AssertionError(f"No option could be picked for {label!r}")

    def _click_button(self, text):
        btn = self.wait.until(lambda d: next((b for b in d.find_elements(
            By.XPATH, f"//button[contains(normalize-space(.),'{text}')]") if b.is_displayed()), None))
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
        self._safe_click(btn)

    def fill_reward_field(self, label, spec):
        if label == "Discounted QTY":      # Stackable Line Item: this field sits in the collapsed Advance Options panel
            self.open_section(self.SEC_ADVANCE_OPTIONS)
            self.fill_field(label, spec)
        elif label.startswith(("Start Date", "End Date")):
            self._pick_start_day(label, spec)
        elif isinstance(spec, dict) and "button" in spec:
            log.info("Click button %r", spec["button"])
            self._click_button(spec["button"])
        elif isinstance(spec, dict) and spec.get("select") == "*":
            log.info("Select first option of %r", label)
            self._select_first(label)
        else:
            self.fill_field(label, spec)

    def create_reward(self, fields, review=None):
        log.info("Create reward: fields=%s review=%s", fields, review)
        first = next(iter(fields))
        WebDriverWait(self.driver, 60).until(
            lambda d: any(f.is_displayed() for f in d.find_elements(By.XPATH, self._form_field_xpath(first))))
        params_open = False
        for label, spec in fields.items():
            if label == "Type" and not params_open:      # Type lives in the collapsed Reward Parameters panel
                self.open_section(self.SEC_REWARD_PARAMS)
                params_open = True
            self.fill_reward_field(label, spec)
        time.sleep(1)
        self.submit_with_review(review)
