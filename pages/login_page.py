from selenium.webdriver.common.by import By

from cstore_automation.config import settings
from cstore_automation.pages.base_page import BasePage
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class LoginPage(BasePage):
    URL = settings.BASE_URL

    HEADING = (By.XPATH, "//h3[normalize-space()='SIGN IN']")
    LOGIN_ID = (By.CSS_SELECTOR, "input[name='loginId']")
    PASSWORD = (By.CSS_SELECTOR, "input[name='password']")
    LOGIN_BUTTON = (By.ID, "login-btn")
    FORGOT_PASSWORD = (By.XPATH, "//button[contains(.,'Forgot Password')]")

    def login(self, username, password):
        if not username or not password:
            raise ValueError(f"No credentials for environment {settings.ENV!r}: set "
                             f"CSTORE_{settings.ENV.upper()}_USERNAME and CSTORE_{settings.ENV.upper()}_PASSWORD in .env")
        log.info("Logging in as %s", username)
        self.type(self.LOGIN_ID, username)
        self.type(self.PASSWORD, password)
        self.click(self.LOGIN_BUTTON)  # enabled only once both fields are valid
        self.wait.until(lambda d: "/login" not in d.current_url)
        log.info("Login successful, now at %s", self.driver.current_url)
        return self

    def open_forgot_password(self):
        self.click(self.FORGOT_PASSWORD)
