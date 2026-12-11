from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support import expected_conditions as EC
from cstore_automation.pages.base_page import BasePage
from cstore_automation.config import settings
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class HomePage(BasePage):
    URL = settings.HOME_URL

    # Header
    PROGRAM_DROPDOWN = (By.XPATH, "//nav//select")
    USER_MENU = (By.XPATH, "//nav//button[contains(.,'Zippy Manager')]")
    PROFILE_LINK = (By.XPATH, "//nav//a[contains(.,'Profile')]")
    CHANGE_PASSWORD_LINK = (By.XPATH, "//nav//a[contains(.,'Change Password')]")
    LOGOUT_LINK = (By.XPATH, "//nav//a[contains(.,'Logout')]")
    NOTIFICATION_BELL = (By.CSS_SELECTOR, "nav button:nth-of-type(2)")
    WELCOME_HEADING = (By.XPATH, "//h1[contains(.,'Welcome to')] | //h2[contains(.,'Welcome to')] | //h3[contains(.,'Welcome to')]")
    WARNING_ALERT = (By.CSS_SELECTOR, "[role='alert']")

    # Home tiles
    TILE_SEE_DASHBOARDS = (By.XPATH, "//*[normalize-space()='See Dashboards']")
    TILE_CHANGE_PROGRAM_SETTINGS = (By.XPATH, "//*[normalize-space()='Change Program Settings']")
    TILE_PROGRAM_DETAILS = (By.XPATH, "//*[normalize-space()='Program Details'][not(ancestor::ul)]")
    TILE_CSTORE = (By.XPATH, "//*[normalize-space()='C-Store']")
    TILE_REPORTING = (By.XPATH, "//*[normalize-space()='Reporting'][not(ancestor::ul)]")
    TILE_SEGMENTS = (By.XPATH, "//*[normalize-space()='Segments'][not(ancestor::ul)]")
    TILE_CSR = (By.XPATH, "//*[normalize-space()='CSR']")

    def open(self):
        self.driver.get(self.URL)
        return self

    def select_program(self, program_name=None):
        """Select a program from the header dropdown.
        Uses PROGRAM_NAME from config/settings.py when no name is passed."""
        program_name = program_name or settings.PROGRAM_NAME
        if not program_name:
            raise ValueError(f"No program name for environment {settings.ENV!r}: set "
                             f"CSTORE_{settings.ENV.upper()}_PROGRAM in .env")
        log.info("Selecting program %r", program_name)
        for attempt in range(3):  # the header re-renders right after login
            try:
                Select(self.find(self.PROGRAM_DROPDOWN)).select_by_visible_text(program_name)
                break
            except StaleElementReferenceException:
                log.warning("Program dropdown went stale (attempt %d)", attempt + 1)
                if attempt == 2:
                    raise
        # wait until the welcome heading shows the new program
        short_name = program_name.split("[")[0].strip()
        if settings.PROGRAM_HEADING_IGNORE_CASE:      # staging only
            def heading_ok(d):
                return any(short_name.lower() in (h.text or "").lower()
                           for h in d.find_elements(*self.WELCOME_HEADING))
            self.wait.until(heading_ok)
        else:
            self.wait.until(EC.text_to_be_present_in_element(self.WELCOME_HEADING, short_name))
        return self

    def selected_program(self):
        return Select(self.find(self.PROGRAM_DROPDOWN)).first_selected_option.text

    def welcome_text(self):
        return self.text_of(self.WELCOME_HEADING)