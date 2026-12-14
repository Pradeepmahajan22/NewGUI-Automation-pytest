from selenium.webdriver.common.by import By
from cstore_automation.pages.base_page import BasePage
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)


class SidebarMenu(BasePage):
    # Section headers (click to expand)
    DASHBOARDS = (By.XPATH, "//a[.//*[normalize-space()='Dashboards']]")
    PROGRAM_SETTINGS = (By.XPATH, "//a[.//*[normalize-space()='Program Settings']]")
    PROGRAM_DETAILS = (By.XPATH, "//a[.//*[normalize-space()='Program Details']]")
    CSTORE = (By.XPATH, "//a[.//*[normalize-space()='CStore']]")
    REPORTING = (By.XPATH, "//a[.//*[normalize-space()='Reporting']]")
    SEGMENTS = (By.XPATH, "//a[.//*[normalize-space()='Segments']]")
    CSR_PANEL = (By.CSS_SELECTOR, "a[href='#/csr/search']")
    HELP = (By.CSS_SELECTOR, "a[href='#/help']")

    # Dashboards
    MANAGEMENT_OVERVIEW = (By.CSS_SELECTOR, "a[href='#/dashboard/1']")
    MEMBERS_DASHBOARD = (By.CSS_SELECTOR, "a[href='#/dashboard/member/2']")
    LOYALTY_PERFORMANCE = (By.CSS_SELECTOR, "a[href='#/dashboard/snt/3']")
    OFFERS_DASHBOARD = (By.CSS_SELECTOR, "a[href='#/dashboard/offers/4']")
    CLUB_ACTIVITY = (By.CSS_SELECTOR, "a[href='#/dashboard/clubs/5']")
    REWARD_ACTIVITY = (By.CSS_SELECTOR, "a[href='#/dashboard/redemptions/6']")
    CAMPAIGN_ANALYSIS = (By.CSS_SELECTOR, "a[href='#/dashboard/campaign/7']")
    AUDIENCE = (By.CSS_SELECTOR, "a[href='#/dashboard/audience/9']")
    LOYALTY_CURRENCY_ACTIVITY = (By.CSS_SELECTOR, "a[href='#/dashboard/earn/12']")

    # Program Settings
    LOYALTY_SETTINGS = (By.CSS_SELECTOR, "a[href='#/settings/basic-settings-new']")
    MOBILE_SETTINGS = (By.CSS_SELECTOR, "a[href='#/settings/mobile-api-settings']")
    EMAIL_SETTINGS = (By.CSS_SELECTOR, "a[href='#/settings/email-settings']")
    ALTRIA_SETTINGS = (By.CSS_SELECTOR, "a[href='#/settings/altria-settings']")
    ALTRIA_PPLUS_REPORT_CONFIG = (By.CSS_SELECTOR, "a[href='#/settings/altriaPersonalizationPlusConfig']")
    ALTRIA_BRAND_CONFIG = (By.CSS_SELECTOR, "a[href='#/settings/altriaBrandConfiguration']")
    ALL_EXPORTS = (By.CSS_SELECTOR, "a[href='#/settings/report-settings']")
    EXPORT_CONFIGURATION = (By.CSS_SELECTOR, "a[href='#/settings/report-targets']")
    CAMPAIGN_TYPE_ORDER = (By.CSS_SELECTOR, "a[href='#/settings/campaign-type-order']")
    PROGRAM_LINKS = (By.CSS_SELECTOR, "a[href='#/settings/program-links']")
    RECEIPT_MESSAGING = (By.CSS_SELECTOR, "a[href='#/settings/receipt-messaging']")
    LOYALTY_PARTNER_CONFIG = (By.CSS_SELECTOR, "a[href='#/settings/loyalty-partner-configuration']")

    # Program Details
    CAMPAIGN_DISPLAY_ORDER = (By.CSS_SELECTOR, "a[href='#/cstore/campaign-display-order']")
    REDEMPTION_CATALOGUE_ORDER = (By.CSS_SELECTOR, "a[href='#/cstore/redemption-catalogue-order']")
    LOYALTY_PROMO_CODES = (By.CSS_SELECTOR, "a[href='#/cstore/loyalty-promo-codes']")
    GRAND_PRIZE = (By.CSS_SELECTOR, "a[href='#/cstore/grand-prize']")
    NOTIFICATION_CENTER = (By.CSS_SELECTOR, "a[href='#/cstore/test-notifications']")

    # CStore
    OFFERS = (By.XPATH, "//a[.//*[normalize-space()='Offers']]")
    PROMOTIONS = (By.XPATH, "//a[.//*[normalize-space()='Promotions']]")
    CREATE_PROMOTION = (By.XPATH, "//a[.//*[normalize-space()='Create Promotion']]")
    REWARDS = (By.XPATH, "//a[.//*[normalize-space()='Rewards']]")
    CREATE_REWARD = (By.XPATH, "//a[.//*[normalize-space()='Create Reward']]")
    CREATE_OFFER = (By.XPATH, "//a[.//*[normalize-space()='Create Offer']]")
    CREATE_OFFER_BASIC = (By.XPATH, "//a[.//*[normalize-space()='Basic']]")
    VIEW_ALL_OFFERS = (By.CSS_SELECTOR, "a[href='#/cstore/discounts']")
    VIEW_ALL_PROMOTIONS = (By.CSS_SELECTOR, "a[href='#/cstore/promotions']")
    VIEW_ALL_REDEMPTION_LEVELS = (By.CSS_SELECTOR, "a[href='#/cstore/levels']")
    VIEW_ALL_REWARDS = (By.CSS_SELECTOR, "a[href='#/cstore/rewards']")
    VIEW_ALL_CURRENCY_CREDIT = (By.CSS_SELECTOR, "a[href='#/cstore/credit-rewards']")
    VIEW_ALL_CLUBS = (By.CSS_SELECTOR, "a[href='#/cstore/clubs']")
    VIEW_ALL_ADVERTISEMENTS = (By.CSS_SELECTOR, "a[href='#/cstore/advertisements']")

    @staticmethod
    def create_offer_submenu(name):
        """Locator for a Create Offer sub-menu: Basic, Happy Hour, Flash, Transaction, Free Item,
        Fixed Price, Dollar Off, Percent Off, Cents Off Per Gallon, Buy X Get Subset of X."""
        return (By.XPATH, f"//a[.//*[normalize-space()='{name}']]")

    def open_create_offer(self, name):
        """CStore > Offers > Create Offer > <name>.

        The sidebar animates open, so a coordinate click can land on the neighbouring item
        (e.g. 'Dollar Off' opened 'Transaction'). Wait for the menu to settle and click the
        exact link element with JS instead.
        """
        import time
        log.info("Menu: CStore > Offers > Create Offer > %s", name)
        for parent in (self.CSTORE, self.OFFERS, self.CREATE_OFFER):
            self.click(parent)
        link = self.wait.until(lambda d: next(
            (a for a in d.find_elements(*self.create_offer_submenu(name)) if a.is_displayed()), None))
        time.sleep(1.5)  # let the expand animation finish
        link = next((a for a in self.driver.find_elements(*self.create_offer_submenu(name))
                     if a.is_displayed()), link)
        self.driver.execute_script("arguments[0].click();", link)

    def open_create_promotion(self, name="Basic"):
        """CStore > Promotions > Create Promotion > <name> (JS-click the exact link, see open_create_offer)."""
        import time
        log.info("Menu: CStore > Promotions > Create Promotion > %s", name)
        for parent in (self.CSTORE, self.PROMOTIONS, self.CREATE_PROMOTION):
            self.click(parent)
        link = self.wait.until(lambda d: next(
            (a for a in d.find_elements(*self.create_offer_submenu(name)) if a.is_displayed()), None))
        time.sleep(1.5)
        link = next((a for a in self.driver.find_elements(*self.create_offer_submenu(name))
                     if a.is_displayed()), link)
        self.driver.execute_script("arguments[0].click();", link)

    def open_create_reward(self, name="Basic"):
        """CStore > Rewards > Create Reward > <name> (JS-click the exact link, see open_create_offer)."""
        import time
        log.info("Menu: CStore > Rewards > Create Reward > %s", name)
        for parent in (self.CSTORE, self.REWARDS, self.CREATE_REWARD):
            self.click(parent)
        link = self.wait.until(lambda d: next(
            (a for a in d.find_elements(*self.create_offer_submenu(name)) if a.is_displayed()), None))
        time.sleep(1.5)
        link = next((a for a in self.driver.find_elements(*self.create_offer_submenu(name))
                     if a.is_displayed()), link)
        self.driver.execute_script("arguments[0].click();", link)

    REDEMPTION_LEVELS = (By.XPATH, "//a[.//*[normalize-space()='Redemption Levels']]")
    ADD_REDEMPTION_LEVEL = (By.XPATH, "//a[.//*[normalize-space()='Add Redemption Level']]")

    def open_add_redemption_level(self, name="Basic"):
        """CStore > Redemption Levels > Add Redemption Level > <name> (JS-click the exact link)."""
        import time
        log.info("Menu: CStore > Redemption Levels > Add Redemption Level > %s", name)
        for parent in (self.CSTORE, self.REDEMPTION_LEVELS, self.ADD_REDEMPTION_LEVEL):
            self.click(parent)
        link = self.wait.until(lambda d: next(
            (a for a in d.find_elements(*self.create_offer_submenu(name)) if a.is_displayed()), None))
        time.sleep(1.5)
        link = next((a for a in self.driver.find_elements(*self.create_offer_submenu(name))
                     if a.is_displayed()), link)
        self.driver.execute_script("arguments[0].click();", link)

    CURRENCY_CREDIT = (By.XPATH, "//a[.//*[normalize-space()='Currency Credit']]")

    def open_currency_credit(self):
        """CStore > Currency Credit > View All Currency Credit (the list; its blue '+' adds a credit)."""
        log.info("Menu: CStore > Currency Credit > View All Currency Credit")
        import time
        for parent in (self.CSTORE, self.CURRENCY_CREDIT):
            self.click(parent)
        time.sleep(2)       # let the sub-menu finish expanding (clicking straight away leaves the lookups empty)
        self.click(self.VIEW_ALL_CURRENCY_CREDIT)

    ADVERTISEMENTS = (By.XPATH, "//a[.//*[normalize-space()='Advertisements']]")
    CREATE_ADVERTISEMENT = (By.XPATH, "//a[.//*[normalize-space()='Create Advertisement']]")

    def open_create_advertisement(self, name="Basic"):
        """CStore > Advertisements > Create Advertisement > <type> (JS-click the exact link)."""
        import time
        log.info("Menu: CStore > Advertisements > Create Advertisement > %s", name)
        for parent in (self.CSTORE, self.ADVERTISEMENTS, self.CREATE_ADVERTISEMENT):
            self.click(parent)
        link = self.wait.until(lambda d: next(
            (a for a in d.find_elements(*self.create_offer_submenu(name)) if a.is_displayed()), None))
        time.sleep(1.5)
        link = next((a for a in self.driver.find_elements(*self.create_offer_submenu(name))
                     if a.is_displayed()), link)
        self.driver.execute_script("arguments[0].click();", link)

    def go_to(self, locator, *parents):
        """Expand parent menus in order, then click the target link."""
        log.info("Menu navigation: %d parent(s) then %s", len(parents), locator)
        for parent in parents:
            self.click(parent)
        self.click(locator)