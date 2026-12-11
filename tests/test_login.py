import pytest
import sys
import os
from pages.login_page import *
from cstore_automation.config import settings
from cstore_automation.pages.login_page import LoginPage


@pytest.mark.smoke
def test_login_page_loads(driver):
    page = LoginPage(driver).open()
    assert page.is_visible(page.LOGIN_BUTTON)


@pytest.mark.smoke
def test_valid_login(driver):
    page = LoginPage(driver).open()
    page.login(settings.USERNAME, settings.PASSWORD)
    assert "login" not in driver.current_url