"""Create Advertisement (Sidebar > CStore > Advertisements > Create Advertisement > <type>).
Every type is created with its checkboxes ticked (Featured, Age Verification Required and, in
Advance Options, KIOSK Ad?, Age Restricted, Marketing Ad, Sweep Stakes) and the mandatory image uploaded."""
import io
import json
import time
import pytest
from cstore_automation.utils.logger import get_logger
from cstore_automation.utils.tags import case
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.advertisement_page import AdvertisementPage

with io.open("test_data/advertisements.json", encoding="utf-8") as f:
    ADS = json.load(f)

log = get_logger(__name__)

pytestmark = [pytest.mark.create, pytest.mark.advertisement, pytest.mark.regression]


@pytest.mark.parametrize("ad", [case(r, r["type"], r["type"]) for r in ADS])
def test_create_advertisement(driver, logged_in, ad):
    log.info("Test data: %s", ad)
    HomePage(driver).select_program()
    SidebarMenu(driver).open_create_advertisement(ad["menu"])
    fields = dict(ad["fields"])
    fields["Advertisement Title"] += time.strftime(" %m%d%H%M%S")      # unique per run
    AdvertisementPage(driver).create_ad(fields, ad.get("checks", []))
