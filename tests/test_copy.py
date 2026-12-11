"""Copy the first offer / promotion in the View All list: Copy icon > Start Date > Submit > Finalize."""
import pytest
from cstore_automation.utils.logger import get_logger
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.copy_page import CopyPage

log = get_logger(__name__)


@pytest.mark.copy
@pytest.mark.create
@pytest.mark.offer
@pytest.mark.regression
def test_copy_offer(driver, logged_in):
    HomePage(driver).select_program()
    menu = SidebarMenu(driver)
    menu.go_to(menu.VIEW_ALL_OFFERS, menu.CSTORE, menu.OFFERS)
    CopyPage(driver).copy_first()


@pytest.mark.copy
@pytest.mark.create
@pytest.mark.promotion
@pytest.mark.regression
def test_copy_promotion(driver, logged_in):
    HomePage(driver).select_program()
    menu = SidebarMenu(driver)
    menu.go_to(menu.VIEW_ALL_PROMOTIONS, menu.CSTORE, menu.PROMOTIONS)
    CopyPage(driver).copy_first()
