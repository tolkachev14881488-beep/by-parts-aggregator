from __future__ import annotations

import re
from urllib.parse import urlparse

_BLOCKED_PATH_FRAGMENTS = (
    "/account/",
    "/cart",
    "/signin",
    "/signup",
    "/login",
    "/news/",
    "/contacts",
    "/faq",
    "/policy",
    "/oem-catalog/",
    "/search-notepad",
    "/masla-",
    "/avtohimiya/",
    "/besplatnaya-dostavka",
    "/oplata-",
    "/pravila",
    "/vozvrat",
    "/sto/",
    "/about/",
    "/compare/",
    "/search/auto/",
    "/auto/",
)


def is_product_url(url: str, store: str) -> bool:
    if not url or not url.startswith("http"):
        return False
    path = urlparse(url).path.lower()
    if path in ("/", ""):
        return False
    if any(x in path for x in _BLOCKED_PATH_FRAGMENTS):
        return False

    if store == "armtek":
        return "/product/" in path

    if store == "davinagaz":
        if "/detail/" in path:
            return bool(re.search(r"art[_-]?id", url, re.I))
        return "/category/" in path and path.count("/") >= 3 and not path.endswith("/category/")

    if store == "amk1":
        # https://amk1.by/pricelist/febi_bilstein/39064/
        if re.search(r"/pricelist/[^/]+/[^/]+/?$", path):
            return True
        return any(x in path for x in ("/product/", "/goods/", "/item/"))

    if store == "motorex":
        return any(x in path for x in ("/product/", "/goods/", "/item/")) and path.count("/") >= 3

    return "/product/" in path or "/detail/" in path or "/goods/" in path


def is_plausible_price(price: float | None) -> bool:
    return price is None or price >= 1.0
