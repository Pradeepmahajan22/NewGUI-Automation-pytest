"""Create Promotion (Sidebar > CStore > Promotions > Create Promotion > Basic)."""
import json
import pytest
from cstore_automation.utils.logger import get_logger
from cstore_automation.utils.tags import case, promo_type
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.promotion_page import PromotionPage

with open("test_data/promotions.json") as f:
    PROMOTIONS = json.load(f)

log = get_logger(__name__)

pytestmark = [pytest.mark.create, pytest.mark.promotion, pytest.mark.regression]


@pytest.mark.parametrize("promo", [case(p, p["name"], promo_type(p)) for p in PROMOTIONS])
def test_create_promotion(driver, logged_in, promo):
    log.info("Test data: %s", promo)
    HomePage(driver).select_program()
    SidebarMenu(driver).open_create_promotion(promo["menu"])
    PromotionPage(driver).create_promotion(promo["fields"], promo.get("review"))
