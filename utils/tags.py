"""Per-type pytest markers: 'Line Item Discount' -> @pytest.mark.line_item_discount."""
import json
import os
import re

import pytest

_DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "test_data")


def slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def promo_type(p):
    return p["review"]["Type"]["select"]


def _load(fn):
    with open(os.path.join(_DATA, fn)) as f:
        return json.load(f)


def all_type_tags():
    """Every type marker used by the create tests (registered in conftest to avoid warnings)."""
    tags = {slug(o["type"]) for o in _load("offers.json")}
    tags |= {slug(o["menu"]) for o in _load("menu_offers.json")}
    tags |= {slug(promo_type(p)) for p in _load("promotions.json")}
    tags |= {slug(r["type"]) for r in _load("rewards.json")}
    tags |= {slug(r["type"]) for r in _load("redemption_levels.json")}
    tags |= {slug(r["type"]) for r in _load("currency_credits.json")}
    tags |= {slug(r["type"]) for r in _load("advertisements.json")}
    return sorted(tags)


def case(data, name, tag):
    """pytest.param for one data row, tagged with its type."""
    return pytest.param(data, id=name, marks=getattr(pytest.mark, slug(tag)))
