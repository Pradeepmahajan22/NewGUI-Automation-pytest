import os
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.promotion_page import PromotionPage
from cstore_automation.utils.logger import get_logger

log = get_logger(__name__)

_PROJECT_IMAGES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_data", "images")
IMAGES = os.getenv("CSTORE_IMAGE_DIR") or _PROJECT_IMAGES      # optional override in .env


def _first_existing(*paths):
    return next((p for p in paths if os.path.isfile(p)), paths[-1])


# 'Advertisement Image' is mandatory. The app checks the shape (height must be ~61% of width): the user's
# image-1061.jpg (1280x791) is accepted; the generated 1080x660 PNG is the fallback.
PRIMARY_IMAGE = _first_existing(os.path.join(IMAGES, "image-1061.jpg"),
                                os.path.join(_PROJECT_IMAGES, "image-1061.jpg"),
                                os.path.join(_PROJECT_IMAGES, "ad_primary_1080x660.png"))
SECONDARY_IMAGE = os.path.join(_PROJECT_IMAGES, "ad_secondary_295x458.png")   # optional, unused by default


class AdvertisementPage(PromotionPage):
    """CStore > Advertisements > Create Advertisement > <type> (Basic, Featured, Tobacco, Alcohol,
    Link To External Site, Kiosk, Marketing, Dover, News).

    Flow: fill Featured Fields, tick checkboxes (Featured, Age Verification Required and, in Advance
    Options, KIOSK Ad?, Age Restricted, Marketing Ad, Sweep Stakes), Submit -> Review Changes dialog ->
    upload the mandatory primary image (click the tile, send the file to the hidden input, press Upload)
    -> Finalize.

    Field specs: text | {"select": "X"} | day-of-month number for Start/End Date.
    """
    DEFAULT_REVIEW = {}          # the Review dialog is already filled from the form; leftovers are auto-filled
    ADVANCE = (By.XPATH, "//mat-expansion-panel-header[.//*[normalize-space()='Advance Options']]")
    MODAL_NO_IMAGE = (By.XPATH, "//ngb-modal-window//*[normalize-space()='No Image']")
    MODAL_FILE_INPUT = (By.CSS_SELECTOR, "ngb-modal-window input[type=file]")
    UPLOAD_BUTTON = (By.XPATH, "//button[normalize-space()='Upload']")

    # ---------- checkboxes ----------
    def _open_advance_options(self):
        """Basic opens with Advance Options collapsed; the wizard types open it already."""
        for h in self.driver.find_elements(*self.ADVANCE):
            if h.is_displayed() and h.get_attribute("aria-expanded") != "true":
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", h)
                self._safe_click(h)
                time.sleep(1)
                return

    def tick(self, label):
        """Tick a mat-checkbox by its label (no-op if it is already on). Clicking the label does not
        register in this app; click the box, and fall back to clicking the input itself."""
        cb = self.wait.until(lambda d: next((c for c in d.find_elements(
            By.XPATH, f"//mat-checkbox[contains(normalize-space(.),'{label}')]") if c.is_displayed()), None))
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", cb)
        inp = cb.find_element(By.CSS_SELECTOR, "input")
        if inp.is_selected():
            log.info("Checkbox %r already ticked", label)
            return
        for how in ("box", "input"):
            if how == "box":
                self._safe_click(cb.find_element(By.CSS_SELECTOR, ".mat-checkbox-inner-container"))
            else:
                self.driver.execute_script("arguments[0].click();", inp)
            time.sleep(0.5)
            if inp.is_selected():
                log.info("Checkbox %r ticked (via %s)", label, how)
                return
        raise AssertionError(f"Checkbox {label!r} could not be ticked")

    def tick_all(self, labels):
        if labels:
            self._open_advance_options()
        for label in labels:
            self.tick(label)

    # ---------- images ----------
    def _upload_image(self, path, tile_index=0):
        """Review dialog > Images: click a 'No Image' tile, give the hidden file input the picture, press Upload."""
        tiles = [t for t in self.driver.find_elements(*self.MODAL_NO_IMAGE) if t.is_displayed()]
        if len(tiles) <= tile_index:
            raise AssertionError(f"Image tile {tile_index} not found in the Review dialog ({len(tiles)} 'No Image' tiles)")
        before = len(self.driver.find_elements(*self.MODAL_FILE_INPUT))
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", tiles[tile_index])
        self._safe_click(tiles[tile_index])
        inp = self.wait.until(lambda d: (d.find_elements(*self.MODAL_FILE_INPUT) or [None])[-1])
        log.info("Uploading %s (file inputs before click: %d)", os.path.basename(path), before)
        inp.send_keys(path)
        btn = self.wait.until(lambda d: next((b for b in d.find_elements(*self.UPLOAD_BUTTON) if b.is_displayed()), None))
        time.sleep(1)
        self._safe_click(btn)
        WebDriverWait(self.driver, 30).until(lambda d: not any(
            b.is_displayed() for b in d.find_elements(*self.UPLOAD_BUTTON)))
        time.sleep(1)

    def _images_needed(self):
        # the Review dialog renders slowly: wait for its Images section before deciding
        try:
            WebDriverWait(self.driver, 60).until(lambda d: d.execute_script(
                "const m=document.querySelector('ngb-modal-window'); return !!m && /Advertisement Image/.test(m.innerText);"))
        except Exception:
            log.warning("Images section never appeared in the Review dialog")
            return False
        return bool(self.driver.execute_script(
            "const m=document.querySelector('ngb-modal-window'); return !!m && /Mandatory Image/.test(m.innerText);"))

    # ---------- submit / review ----------
    def submit_with_review(self, review=None, secondary_image=False):
        spec = {**self.DEFAULT_REVIEW, **(review or {})}
        log.info("Submit; review data: %s", spec)
        WebDriverWait(self.driver, 45).until(EC.element_to_be_clickable(self.SUBMIT))
        self.click(self.SUBMIT)
        self.wait.until(lambda d: any(m.is_displayed() for m in d.find_elements(By.XPATH, self.MODAL)))
        log.info("Review Changes dialog open")
        for label, value in spec.items():
            self._review_fill(label, value)
        time.sleep(2)
        if self._images_needed():
            self._upload_image(PRIMARY_IMAGE, 0)
        if secondary_image:
            self._upload_image(SECONDARY_IMAGE, 0)      # the primary tile no longer says 'No Image'
        self._autofill_review()
        self.finalize()

    def create_ad(self, fields, checks=(), secondary_image=False):
        log.info("Create advertisement: fields=%s checks=%s", fields, list(checks))
        first = next(iter(fields))
        WebDriverWait(self.driver, 60).until(
            lambda d: any(f.is_displayed() for f in d.find_elements(By.XPATH, self._form_field_xpath(first))))
        for label, spec in fields.items():
            if label.startswith(("Start Date", "End Date")):
                self._pick_start_day(label, spec)
            else:
                self.fill_field(label, spec)
        self.tick_all(checks)
        time.sleep(1)
        self.submit_with_review(secondary_image=secondary_image)
