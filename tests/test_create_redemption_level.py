"""Add Redemption Level (Sidebar > CStore > Redemption Levels > Add Redemption Level > Basic)."""
import io
import json
import time
import pytest
from cstore_automation.utils.logger import get_logger
from cstore_automation.utils.tags import case
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.redemption_level_page import RedemptionLevelPage

with io.open("test_data/redemption_levels.json", encoding="utf-8") as f:
    LEVELS = json.load(f)

log = get_logger(__name__)

pytestmark = [pytest.mark.create, pytest.mark.redemption_level, pytest.mark.regression]


@pytest.mark.parametrize("level", [case(r, r["type"], r["type"]) for r in LEVELS])
def test_create_redemption_level(driver, logged_in, level):
    log.info("Test data: %s", level)
    HomePage(driver).select_program()
    SidebarMenu(driver).open_add_redemption_level("Basic")
    fields = dict(level["fields"])
    fields["Redemption Level Name"] += time.strftime(" %m%d%H%M%S")     # keep names unique per run
    # The app rejects an ACTIVE level whose currency+amount already exists ("Cannot add active level
    # using this Amount"), so use a fresh amount each run (data amount is only the starting point).
    fields["Amount"] = str(1000 + int(time.time()) % 9000)
    RedemptionLevelPage(driver).create_level(fields)
