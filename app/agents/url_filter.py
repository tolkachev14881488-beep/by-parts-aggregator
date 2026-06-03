from __future__ import annotations

from urllib.parse import urlparse

# Paths that are never product detail pages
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
    "/search?",
    "/search/",
    "/auto/",
    "/catalog/passenger",
)


def is_product_url(url: str, store: str) -> bool:
    if not url or not url.startswith("http"):
        return False
    path = urlparse(url).path.lower()
    if any(x in path for x in _BLOCKED_PATH_FRAGMENTS):
        return False
    if path in ("/", ""):
        return False

    if store == "armtek":
        return "/product/" in path

    if store == "davinagaz":
        return "/detail/" in path and "artid" in url.lower()

    if store == "amk1":
        return any(x in path for x in ("/product/", "/goods/", "/item/")) or (
            path.count("/") >= 3 and "/catalog/" not in path and "/oem-" not in path
        )

    if store == "motorex":
        return any(x in path for x in ("/product/", "/goods/", "/item/", "/catalog/")) and path.count("/") >= 3

    return "/product/" in path or "/detail/" in path or "/goods/" in path


def is_plausible_price(price: float | None) -> bool:
    return price is None or price >= 1.0
