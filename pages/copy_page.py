import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.promotion_page import PromotionPage
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class CopyPage(PromotionPage):
    """Copy an existing offer/promotion: View All list > first row > Copy icon > Start Date > Submit > Finalize."""

    ROWS = (By.CSS_SELECTOR, "tr.record-row")
    COPY_BUTTON = (By.CSS_SELECTOR, "button.btn.btn-info")      # teal icon, top right of the details page
    START_DATE = "Start Date(mm/dd/yyyy)"

    def open_first_from_list(self):
        rows = WebDriverWait(self.driver, 60).until(
            lambda d: d.find_elements(*self.ROWS) or None)
        self.wait_for_loader()
        row = rows[0]
        cells = row.find_elements(By.TAG_NAME, "td")
        log.info("Copying first row: %s", " | ".join(c.text for c in cells[:5]))
        name = cells[2].text
        self.driver.execute_script("arguments[0].click();", cells[2])   # name cell opens the details page
        return name

    def _click_copy(self):
        """Click the visible Copy icon and wait for the add-form URL; retry if the click is swallowed."""
        for attempt in range(4):
            btn = WebDriverWait(self.driver, 60).until(lambda d: next(
                (b for b in d.find_elements(*self.COPY_BUTTON) if b.is_displayed()), None))
            self.wait_for_loader()
            time.sleep(1.5)
            log.info("Clicking Copy (try %d)", attempt + 1)
            try:
                btn.click()
            except Exception:
                self.driver.execute_script("arguments[0].click();", btn)
            try:
                WebDriverWait(self.driver, 10).until(lambda d: "add-form" in d.current_url)
                return
            except Exception:
                log.warning("Copy click did not open the form")
        raise AssertionError("Copy icon never opened the copy form")

    def copy_first(self, start_day=28):
        self.open_first_from_list()
        self._click_copy()
        log.info("Copy clicked; waiting for the prefilled form")
        WebDriverWait(self.driver, 60).until(lambda d: any(
            f.is_displayed() for f in d.find_elements(By.XPATH, self._form_field_xpath(self.START_DATE))))
        self._pick_start_day(self.START_DATE, start_day)
        WebDriverWait(self.driver, 45).until(EC.element_to_be_clickable(self.SUBMIT))
        self.click(self.SUBMIT)
        self.finalize()
