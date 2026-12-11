import json
import pytest
from cstore_automation.utils.logger import get_logger
from cstore_automation.utils.tags import case
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.create_offer_page import CreateOfferPage

with open("test_data/offers.json") as f:
    OFFERS = json.load(f)

log = get_logger(__name__)

pytestmark = [pytest.mark.create, pytest.mark.offer, pytest.mark.regression]


@pytest.mark.parametrize("offer", [case(o, o["type"], o["type"]) for o in OFFERS])
def test_create_offer(driver, logged_in, offer):
    log.info("Test data: %s", offer)
    HomePage(driver).select_program()
    menu = SidebarMenu(driver)
    menu.go_to(menu.CREATE_OFFER_BASIC, menu.CSTORE, menu.OFFERS, menu.CREATE_OFFER)
    CreateOfferPage(driver).create_offer(offer["basic"], offer["type"], offer["params"])