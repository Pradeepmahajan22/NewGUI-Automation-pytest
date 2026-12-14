"""Add Currency Credit (Sidebar > CStore > Currency Credit > View All > '+'): every currency type,
every reward type, and combinations (several reward types in one credit)."""
import io
import json
import time
import pytest
from cstore_automation.utils.logger import get_logger
from cstore_automation.utils.tags import case
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.currency_credit_page import CurrencyCreditPage

with io.open("test_data/currency_credits.json", encoding="utf-8") as f:
    CREDITS = json.load(f)

log = get_logger(__name__)

pytestmark = [pytest.mark.create, pytest.mark.currency_credit, pytest.mark.regression]


@pytest.mark.parametrize("credit", [case(r, r["type"], r["type"]) for r in CREDITS])
def test_create_currency_credit(driver, logged_in, credit):
    log.info("Test data: %s", credit)
    HomePage(driver).select_program()
    SidebarMenu(driver).open_currency_credit()
    fields = dict(credit["fields"])
    fields["Name"] += time.strftime(" %m%d%H%M%S")      # unique name per run
    CurrencyCreditPage(driver).create_credit(fields)
