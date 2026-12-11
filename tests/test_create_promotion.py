"""Create Promotion (Sidebar > CStore > Promotions > Create Promotion > Basic)."""
import json
import pytest
from cstore_automation.utils.logger import get_logger
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.promotion_page import PromotionPage

with open("test_data/promotions.json") as f:
    PROMOTIONS = json.load(f)

log = get_logger(__name__)


@pytest.mark.parametrize("promo", PROMOTIONS, ids=[p["name"] for p in PROMOTIONS])
def test_create_promotion(driver, logged_in, promo):
    log.info("Test data: %s", promo)
    HomePage(driver).select_program()
    SidebarMenu(driver).open_create_promotion(promo["menu"])
    PromotionPage(driver).create_promotion(promo["fields"], promo.get("review"))
