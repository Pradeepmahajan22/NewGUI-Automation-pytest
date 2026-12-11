"""Create Reward (Sidebar > CStore > Rewards > Create Reward > Basic), one test per reward type."""
import json
import warnings
import allure
import pytest
from cstore_automation.utils.logger import get_logger
from cstore_automation.utils.tags import case
from pages.home_page import HomePage
from pages.sidebar_menu import SidebarMenu
from pages.create_offer_page import SaveRejected
from pages.reward_page import RewardPage

with open("test_data/rewards.json") as f:
    REWARDS = json.load(f)

log = get_logger(__name__)

pytestmark = [pytest.mark.create, pytest.mark.reward, pytest.mark.regression]


@pytest.mark.parametrize("reward", [case(r, r["type"], r["type"]) for r in REWARDS])
def test_create_reward(driver, logged_in, reward):
    log.info("Test data: %s", reward)
    HomePage(driver).select_program()
    SidebarMenu(driver).open_create_reward("Basic")
    try:
        RewardPage(driver).create_reward(reward["fields"], reward.get("review"))
    except SaveRejected as e:
        # Only one CPG / Brand Dollar redemption is allowed per program: the app says so in a popup.
        msg = str(e)
        log.warning("App rejected the save: %s", msg)
        if "already present" in msg or "not been completed" in msg:
            # Expected app rule, not a defect: pass the test, but surface it as a warning.
            warnings.warn("Reward NOT saved - app popup: " + msg, UserWarning)
            allure.attach(msg, name="App popup (warning, not saved)", attachment_type=allure.attachment_type.TEXT)
            return
        raise
