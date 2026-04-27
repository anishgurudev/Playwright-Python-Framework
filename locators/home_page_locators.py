# ============================================================
# locators/home_page_locators.py — Home Page Element Selectors
#
# RULES FOR THIS FILE:
#   1. ONLY locator strings live here — no Playwright/page imports
#   2. Use descriptive names (SEARCH_BAR not INPUT1)
#   3. Prefer: data-testid > aria-label > CSS class > XPath
#      (data-testid survives UI redesigns; class names often don't)
#   4. Group by page section with comments
#   5. All strings are constants — use UPPER_SNAKE_CASE
#
# HOW TO FIND SELECTORS:
#   1. Open Chrome DevTools → Elements tab
#   2. Right-click element → Copy → Copy selector
#   3. Or use Playwright Codegen: `playwright codegen https://restaurantware.com`
#
# SELECTOR PRIORITY (most stable → least stable):
#   1. data-testid="..."     ← Best: explicit test hooks
#   2. aria-label="..."      ← Good: accessibility labels
#   3. role + name           ← Good: semantic HTML
#   4. id="..."              ← OK: IDs are usually stable
#   5. CSS class             ← Risky: classes change with redesigns
#   6. XPath                 ← Last resort: brittle, hard to read
# ============================================================


class HomePageLocators:
    """
    All CSS/XPath selectors for the Restaurantware Home Page.

    Usage in page classes:
        from locators.home_page_locators import HomePageLocators
        LOC = HomePageLocators
        search_box = page.locator(LOC.SEARCH_BAR)
    """

    # ── Navigation / Header ────────────────────────────────────────────────────
    # The top navigation bar that appears on every page

    LOGO = "a.header__logo-image, img[alt='Restaurantware']"
    """Main site logo — clicking returns to homepage"""

    SEARCH_BAR = "input#search, input[name='search'], input[placeholder*='Search']"
    """Search input field in the header"""

    SEARCH_BUTTON = "button[type='submit'][aria-label*='search'], .search-form button[type='submit']"
    """Submit button next to the search bar"""

    CART_ICON = "a[href*='/cart'], .cart-icon, [data-action='open-mini-cart']"
    """Shopping cart icon — shows item count badge"""

    CART_COUNT = ".cart-count, .header__cart-count, [data-cart-count]"
    """Number badge on cart icon showing item quantity"""

    NAV_MENU_ITEMS = "nav ul li a, .navPages-item a"
    """All top-level navigation menu links"""

    ACCOUNT_ICON = "a[href*='/account'], .account-icon, [aria-label*='account']"
    """User account icon / login link"""

    # ── Hero / Banner Section ──────────────────────────────────────────────────

    HERO_BANNER = ".heroCarousel, .hero-section, [data-banner], .hero"
    """Main rotating banner/carousel at the top of the homepage"""

    HERO_BANNER_SLIDES = ".heroCarousel-slide, .hero-slide"
    """Individual slides within the hero carousel"""

    HERO_CTA_BUTTON = ".heroCarousel-slide a.button, .hero-slide a[href]"
    """Call-to-action buttons on hero banner slides"""

    # ── Category / Featured Sections ──────────────────────────────────────────

    CATEGORY_CARDS = ".category-card, .featured-category, [data-category-card]"
    """Product category tiles on the homepage"""

    CATEGORY_CARD_TITLE = ".category-card__title, .featured-category h3"
    """Title text within each category card"""

    FEATURED_PRODUCTS = ".productGrid .product, .featured-products .card"
    """Featured product cards shown on the homepage"""

    FEATURED_PRODUCT_TITLE = ".card-title a, .product-title a"
    """Product name links within featured product cards"""

    FEATURED_PRODUCT_PRICE = ".price--withoutTax, .card-text--price"
    """Price labels on featured products"""

    # ── Promotional Banners ────────────────────────────────────────────────────

    PROMO_BANNER = ".promotions, .promo-banner, [data-promo]"
    """Promotional strips/banners (free shipping, discounts)"""

    # ── Footer ────────────────────────────────────────────────────────────────

    FOOTER = "footer, .footer"
    """Page footer element"""

    FOOTER_LINKS = "footer a, .footer a"
    """All clickable links within the footer"""

    NEWSLETTER_EMAIL_INPUT = "input[name='nl_email'], footer input[type='email']"
    """Email input in footer newsletter subscription"""

    NEWSLETTER_SUBMIT = "footer button[type='submit'], .newsletter-form button"
    """Newsletter subscription submit button"""

    # ── Popups / Overlays ──────────────────────────────────────────────────────
    # These may appear on first visit and must be dismissed before interacting

    COOKIE_ACCEPT_BTN = "#cookie-accept, [aria-label*='accept cookie'], .cookie-btn"
    """Cookie consent accept button"""

    EMAIL_POPUP_CLOSE = ".modal-close, [aria-label='Close'], .emailreview-close"
    """Close button on email subscription popups"""

    OVERLAY = ".modal-overlay, .popup-overlay, .lightbox-overlay"
    """Generic page overlay that blocks interaction"""
