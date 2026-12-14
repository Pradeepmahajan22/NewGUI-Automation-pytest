import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.wizard_offer_page import WizardOfferPage
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class RedemptionLevelPage(WizardOfferPage):
    """CStore > Redemption Levels > Add Redemption Level > Basic ('Add Level').

    One Featured Fields panel: Redemption Level Name, Status (Active|Inactive), Currency (S&D|Points),
    Amount. Unlike offers/rewards there is NO Review Changes dialog: Submit saves straight away and the
    app shows 'Saved Successfully!' with an Okay button.
    """

    def create_level(self, fields):
        log.info("Create redemption level: %s", fields)
        first = next(iter(fields))
        WebDriverWait(self.driver, 60).until(
            lambda d: any(f.is_displayed() for f in d.find_elements(By.XPATH, self._form_field_xpath(first))))
        self.wait_for_loader()
        self.fill_fields(fields)
        time.sleep(1)
        WebDriverWait(self.driver, 45).until(EC.element_to_be_clickable(self.SUBMIT))
        self.click(self.SUBMIT)
        if not self.is_visible(self.SUCCESS_TEXT, timeout=60):
            raise AssertionError(f"Redemption level was not saved: no 'Saved Successfully'. "
                                 f"Popup text: {self.popup_text()!r}")
        log.info("Saved Successfully shown; clicking Okay")
        self.click(self.SUCCESS_OKAY)
