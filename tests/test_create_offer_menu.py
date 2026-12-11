"""Create Offer via the sidebar sub-menus other than 'Basic'
(Sidebar > CStore > Offers > Create Offer > <menu>)."""
import json
import pytest
from cstore_automation.utils.logger import get_logger
from cstore_automation.utils.tags import case
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.wizard_offer_page import WizardOfferPage

with open("test_data/menu_offers.json") as f:
    MENU_OFFERS = json.load(f)

log = get_logger(__name__)

pytestmark = [pytest.mark.create, pytest.mark.offer, pytest.mark.regression]


@pytest.mark.parametrize("offer", [case(o, o["menu"], o["menu"]) for o in MENU_OFFERS])
def test_create_offer_from_menu(driver, logged_in, offer):
    log.info("Test data: %s", offer)
    HomePage(driver).select_program()
    menu = SidebarMenu(driver)
    menu.open_create_offer(offer["menu"])
    WizardOfferPage(driver).create_offer(offer["fields"], offer.get("review"))
