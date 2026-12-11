import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, ElementClickInterceptedException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys

from cstore_automation.config import settings
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class BasePage:
    URL = settings.BASE_URL

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, settings.TIMEOUT)

    def open(self):
        log.info("Opening %s", self.URL)
        for attempt in range(settings.PAGE_LOAD_RETRIES):
            try:
                self.driver.get(self.URL)
                break
            except TimeoutException:
                log.warning("Page load timed out (attempt %d/%d)", attempt + 1, settings.PAGE_LOAD_RETRIES)
                if attempt == settings.PAGE_LOAD_RETRIES - 1:
                    raise
        return self

    def find(self, locator):
        return self.wait.until(EC.presence_of_element_located(locator))

    LOADER = (By.CSS_SELECTOR, ".loader")

    LOADER_TIMEOUT = 60   # QA sometimes keeps the loader up for 30+ s

    def wait_for_loader(self, timeout=None):
        timeout = timeout or self.LOADER_TIMEOUT
        try:
            WebDriverWait(self.driver, timeout).until(EC.invisibility_of_element_located(self.LOADER))
        except TimeoutException:
            log.warning("Loader still visible after %ss", timeout)

    def click(self, locator):
        log.debug("Click %s", locator)
        for attempt in range(4):
            self.wait_for_loader()
            el = self.wait.until(EC.element_to_be_clickable(locator))
            self.driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center'});", el)
            try:
                el.click()
                return
            except ElementClickInterceptedException:
                # loader / lingering overlay on top: wait and retry
                log.warning("Click intercepted (attempt %d) on %s, retrying", attempt + 1, locator)
                time.sleep(1)
        # last resort: bypass the overlay with a JS click
        log.warning("Falling back to JS click on %s", locator)
        self.driver.execute_script("arguments[0].click();", el)

    def type(self, locator, text):
        log.debug("Type into %s", locator)
        el = self.wait.until(EC.visibility_of_element_located(locator))
        el.clear()
        el.send_keys(text)

    def text_of(self, locator):
        return self.wait.until(EC.visibility_of_element_located(locator)).text

    def is_visible(self, locator, timeout=None):
        try:
            WebDriverWait(self.driver, timeout or settings.TIMEOUT).until(
                EC.visibility_of_element_located(locator))
            return True
        except TimeoutException:
            return False
