import os
import sys

import pytest

# allow both `pages.x` and `cstore_automation.x` imports regardless of cwd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from cstore_automation.utils.logger import setup_logging, start_test_log, stop_test_log, get_logger

setup_logging()
log = get_logger("conftest")


def pytest_addoption(parser):
    parser.addoption("--email", action="store_true", default=False,
                     help="Email every test case + result when the run finishes (SMTP settings in .env, "
                          "see utils/emailer.py)")
    parser.addoption("--headless", action="store_true", default=False)
    parser.addoption("--env", action="store", default=os.getenv("CSTORE_ENV", "qa"),
                     help="Environment: qa (default), staging, prod1, prod2, prod3, ampm. "
                          "URLs/credentials come from .env (see config/settings.py)")
    parser.addoption("--login", action="store", default="each", choices=["each", "once"],
                     help="each (default): log in again in a fresh browser for every test. "
                          "once: log in one time and reuse the browser for all tests; if the session is "
                          "logged out in between, log in again and continue with the next test")
    parser.addoption("--allow-prod", action="store_true", default=False,
                     help="Allow tests that CREATE offers/promotions on prod1/prod2/prod3/ampm")
    parser.addoption("--menu", action="store", default="all",
                     help="Create Offer sidebar sub-menus to run: 'all' (default) or a comma-separated list "
                          "of: Basic, Happy Hour, Flash, Transaction, Free Item, Fixed Price, Dollar Off, "
                          "Percent Off, Cents Off Per Gallon, Buy X Get Subset of X, Promotion, Copy, Reward, Redemption, Currency, Advertisement")
    parser.addoption("--offers", action="store", default="all",
                     help="Offer types to run: 'all' (default) or a comma-separated list of "
                          "names/partial names, e.g. --offers \"Line Item,Transaction Level\"")


def pytest_configure(config):
    from cstore_automation.utils.tags import all_type_tags
    for tag in all_type_tags():
        config.addinivalue_line("markers", f"{tag}: offer/promotion type tag")
    """Export the chosen environment before any page/settings module is imported."""
    os.environ["CSTORE_ENV"] = config.getoption("--env").strip().lower()
    from cstore_automation.config import settings
    log.info("Environment: %s -> %s", settings.ENV, settings.BASE_URL)


def pytest_report_header(config):
    from cstore_automation.config import settings
    return f"cstore environment: {settings.ENV} ({settings.BASE_URL})"


def _match(wanted, names):
    """Exact (case-insensitive) match first; fall back to substring if nothing matches exactly."""
    sel = set()
    for w in wanted:
        exact = [n for n in names if n.lower() == w]
        sel.update(exact or [n for n in names if w in n.lower()])
    return sel


def _tokens(config, opt):
    vals = [w.strip().lower() for w in config.getoption(opt).split(",") if w.strip()]
    return None if (not vals or vals == ["all"]) else vals


def pytest_collection_modifyitems(config, items):
    """Select which Create Offer tests run.

    --menu   picks the sidebar sub-menus: 'Basic' = tests/test_create_offer.py (8 offer types),
             any other name = the matching wizard test in tests/test_create_offer_menu.py.
    --offers picks the offer types inside 'Basic'.
    Both match exact names first, then fall back to a case-insensitive substring.
    """
    from cstore_automation.config import settings
    if settings.ENV in settings.PROTECTED_ENVIRONMENTS and not config.getoption("--allow-prod"):
        creating = [i for i in items if any(k in i.nodeid for k in
                    ("test_create_offer", "test_create_promotion", "test_copy",
                                                      "test_create_reward", "test_create_redemption_level",
                                                      "test_create_currency_credit",
                                                      "test_create_advertisement"))]
        if creating:
            log.warning("Environment %s is protected: skipping %d create tests (use --allow-prod)",
                        settings.ENV, len(creating))
            skip = pytest.mark.skip(reason=f"creates data; {settings.ENV} needs --allow-prod")
            for i in creating:
                i.add_marker(skip)
    menus, offers = _tokens(config, "--menu"), _tokens(config, "--offers")
    if menus is None and offers is None:
        return

    def case_id(item):
        return item.nodeid.split("[", 1)[-1].rstrip("]")

    basic = [i for i in items if "test_create_offer.py" in i.nodeid]
    wizard = [i for i in items if "test_create_offer_menu.py" in i.nodeid]
    promo = [i for i in items if "test_create_promotion.py" in i.nodeid]
    ids = {i: case_id(i) for i in basic + wizard}

    drop = set()
    if menus is not None and "copy" not in menus:
        drop.update(i for i in items if "test_copy.py" in i.nodeid)   # copy tests run with 'all' or --menu copy
    if menus is not None and "reward" not in menus:
        drop.update(i for i in items if "test_create_reward.py" in i.nodeid)   # rewards: 'all' or --menu reward
    if menus is not None and not any(m.startswith("redemption") for m in menus):
        drop.update(i for i in items if "test_create_redemption_level.py" in i.nodeid)   # 'all' or --menu redemption
    if menus is not None and not any(m.startswith("currency") for m in menus):
        drop.update(i for i in items if "test_create_currency_credit.py" in i.nodeid)    # 'all' or --menu currency
    if menus is not None and not any(m.startswith("advert") for m in menus):
        drop.update(i for i in items if "test_create_advertisement.py" in i.nodeid)      # 'all' or --menu advertisement
    if menus is not None:
        want_basic = "basic" in menus
        if not any(m.startswith("promotion") for m in menus):
            drop.update(promo)      # promotions run only when asked for (--menu promotion) or with 'all'
        wizard_names = {ids[i] for i in wizard}
        keep_wizard = _match([m for m in menus if m != "basic" and not m.startswith(("promotion", "redemption", "currency", "advert"))],
                             list(wizard_names))
        if not want_basic:
            drop.update(basic)
        drop.update(i for i in wizard if ids[i] not in keep_wizard)
    if offers is not None:
        keep_basic = _match(offers, [ids[i] for i in basic])
        drop.update(i for i in basic if ids[i] not in keep_basic)

    config.hook.pytest_deselected(items=list(drop))
    items[:] = [i for i in items if i not in drop]


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Expose each phase's result on the item so fixtures can react to a failed test."""
    outcome = yield
    setattr(item, "rep_" + call.when, outcome.get_result())


@pytest.fixture(autouse=True)
def test_log(request):
    """One log file per test (reports/logs/tests/<test>.log), attached to Allure and logged with its result."""
    handler, path = start_test_log(request.node.name)
    log.info("=" * 20 + " START %s " + "=" * 20, request.node.nodeid)
    yield
    rep = getattr(request.node, "rep_call", None)
    setup_rep = getattr(request.node, "rep_setup", None)
    if rep is not None:
        outcome = "FAILED" if rep.failed else ("SKIPPED" if rep.skipped else "PASSED")
        if rep.failed:
            log.error("Failure details:\n%s", rep.longreprtext)
    elif setup_rep is not None and setup_rep.failed:
        outcome = "ERROR (setup)"
        log.error("Setup failure:\n%s", setup_rep.longreprtext)
    else:
        outcome = "UNKNOWN"
    log.info("=" * 20 + " END %s -> %s " + "=" * 20, request.node.name, outcome)
    stop_test_log(handler)
    try:
        import allure
        allure.attach.file(path, name="test log", attachment_type=allure.attachment_type.TEXT)
    except Exception:
        pass


_SHARED = {"driver": None}


def _make_driver(config):
    opts = Options()
    opts.add_argument("--start-maximized")
    opts.add_argument("--ignore-certificate-errors")  # for QA certs
    if config.getoption("--headless"):
        opts.add_argument("--headless=new")
        opts.add_argument("--window-size=1920,1080")
    log.info("Starting Chrome (headless=%s)", config.getoption("--headless"))
    drv = webdriver.Chrome(options=opts)
    from cstore_automation.config import settings
    if settings.PAGE_LOAD_TIMEOUT:
        drv.set_page_load_timeout(settings.PAGE_LOAD_TIMEOUT)
    return drv


def _alive(drv):
    try:
        drv.current_url
        return True
    except Exception:
        return False


def _save_screenshot(drv, request):
    """Always save a screenshot: reports/screenshots/passed or /failed, and attach it to Allure."""
    rep = getattr(request.node, "rep_call", None)
    if rep is None:
        return
    try:
        import re
        import allure
        png = drv.get_screenshot_as_png()
        status = "failed" if rep.failed else "passed"
        name = re.sub(r"[^A-Za-z0-9_.-]+", "_", request.node.name)
        folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports", "screenshots", status)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name + ".png"), "wb") as fh:
            fh.write(png)
        allure.attach(png, name=f"{status} screenshot", attachment_type=allure.attachment_type.PNG)
    except Exception:
        pass  # never mask the real test result


@pytest.fixture
def driver(request):
    """--login each (default): a new browser per test.
    --login once: ONE browser shared by every test that uses `logged_in` (tests that need a logged-out
    browser, e.g. login / forgot password, still get their own)."""
    share = (request.config.getoption("--login") == "once" and "logged_in" in request.fixturenames)
    if share:
        drv = _SHARED["driver"]
        if drv is None or not _alive(drv):
            log.info("Shared browser missing or closed: starting a new one")
            _SHARED["driver"] = drv = _make_driver(request.config)
        yield drv
        try:
            log.info("Final URL: %s", drv.current_url)
        except Exception:
            pass
        _save_screenshot(drv, request)
        return
    drv = _make_driver(request.config)
    yield drv
    try:
        log.info("Final URL: %s", drv.current_url)
    except Exception:
        pass
    _save_screenshot(drv, request)
    drv.quit()


_RESULTS = {}      # nodeid -> (outcome, detail); the last attempt wins (reruns overwrite)


def pytest_runtest_logreport(report):
    if report.outcome == "rerun":
        return
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed") \
            or (report.when == "teardown" and report.failed):
        outcome = {"passed": "PASSED", "failed": "FAILED", "skipped": "SKIPPED"}[report.outcome]
        if report.when != "call" and report.failed:
            outcome = "ERROR"
        detail = ""
        if report.failed:
            errs = [ln[2:].strip() for ln in report.longreprtext.splitlines() if ln.startswith("E ")]
            detail = (errs[0] if errs else "")[:300]
        _RESULTS[report.nodeid] = (outcome, detail)


def _email_summary(session):
    from cstore_automation.config import settings
    from cstore_automation.utils import emailer
    if not session.config.getoption("--email"):
        return
    if not emailer.is_configured():
        log.warning("--email given but EMAIL_TO / EMAIL_SMTP_HOST are not set in .env: no email sent")
        return
    import time
    start = getattr(session.config, "_cstore_start", time.time())
    results = [(n, o, d) for n, (o, d) in _RESULTS.items()]
    report = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reports", "report.html")
    try:
        emailer.send(emailer.build_message(results, settings.ENV, time.time() - start, report))
    except Exception as e:      # never turn a finished run into a failure because of mail
        log.error("Could not send the run summary email: %s", e)


def pytest_sessionstart(session):
    import time
    session.config._cstore_start = time.time()


def pytest_sessionfinish(session, exitstatus):
    # _email_summary(session)   # DISABLED for now (Mailgun login rejected); uncomment to re-enable --email
    drv = _SHARED.pop("driver", None)
    if drv is not None:
        try:
            drv.quit()
        except Exception:
            pass


def _on_login_page(drv):
    from selenium.webdriver.common.by import By
    return "/login" in drv.current_url or bool(drv.find_elements(By.CSS_SELECTOR, "input[name='loginId']"))


@pytest.fixture
def logged_in(driver, request):
    from cstore_automation.config import settings
    from cstore_automation.pages.login_page import LoginPage
    if request.config.getoption("--login") == "once":
        # reuse the session; if it was logged out (or the page is stuck) log in again and carry on
        for _ in range(3):      # clear any 'Leave page?' alert left by the previous test
            try:
                driver.switch_to.alert.accept()
            except Exception:
                break
        try:
            driver.get(settings.HOME_URL)
            if not _on_login_page(driver):
                import time
                time.sleep(1)
                if not _on_login_page(driver):
                    log.info("Reusing the existing login session")
                    return driver
            log.info("Session expired / logged out: logging in again")
        except Exception as e:
            log.warning("Could not reuse the session (%s): logging in again", e)
    LoginPage(driver).open().login(settings.USERNAME, settings.PASSWORD)
    LoginPage(driver).wait.until(lambda d: "login" not in d.current_url)
    return driver
