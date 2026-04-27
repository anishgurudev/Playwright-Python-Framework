# ============================================================
# pages/home_page.py — Home Page Object
# Equivalent to HomePage.java in the Java framework
#
# RESPONSIBILITY:
#   Provides high-level USER ACTIONS for the Home Page.
#   It does NOT contain assertions — tests do that.
#   It does NOT contain raw selectors — locators/ does that.
#
# PATTERN: Every method returns `self` (or typed page object) to
#          enable fluent/method-chaining in tests:
#
#   home.navigate().dismiss_popups().search("plates")
#
# DEPENDENCY GRAPH:
#   HomePage → BasePage → ActionUtils, WaitUtils, JSUtils
#   HomePage → HomePageLocators (selectors only)
# ============================================================

from playwright.sync_api import Page

from base.base_page import BasePage
from locators.home_page_locators import HomePageLocators
from utils.logger import log

# Shorthand alias — avoids typing HomePageLocators.SEARCH_BAR everywhere
LOC = HomePageLocators


class HomePage(BasePage):
    """
    Page Object for the Restaurantware Home Page.

    Use this class in tests for ALL home page interactions.
    Never call page.locator() or page.click() directly in tests.
    """

    def __init__(self, page: Page):
        """
        Call parent __init__ to initialize all utilities.
        Then set up any page-specific locators as instance variables.

        WHY STORE LOCATORS AS INSTANCE VARIABLES?
          Lazy Playwright Locators are cheap to create.
          Storing them reads better than calling self.locate() in every method.
          Unlike Selenium WebElements, they don't go stale.
        """
        # Must call super().__init__ to get self.actions, self.waits, self.js etc.
        super().__init__(page)

        # ── Page-specific Locators ──────────────────────────────────────────────
        # Store as instance variables for readability in action methods below.
        # These are LAZY — DOM query happens only when you call .click(), .fill() etc.

        self.search_bar = self.locate(LOC.SEARCH_BAR)
        self.search_button = self.locate(LOC.SEARCH_BUTTON)
        self.logo = self.locate(LOC.LOGO)
        self.cart_icon = self.locate(LOC.CART_ICON)
        self.cart_count = self.locate(LOC.CART_COUNT)
        self.hero_banner = self.locate(LOC.HERO_BANNER)
        self.category_cards = self.locate(LOC.CATEGORY_CARDS)
        self.featured_products = self.locate(LOC.FEATURED_PRODUCTS)
        self.footer = self.locate(LOC.FOOTER)
        self.cookie_btn = self.locate(LOC.COOKIE_ACCEPT_BTN)
        self.email_popup_close = self.locate(LOC.EMAIL_POPUP_CLOSE)

    # ── Navigation ─────────────────────────────────────────────────────────────

    def open(self) -> "HomePage":
        """
        Navigate to the Home Page URL and wait for it to load.

        Returns self for method chaining:
            home = HomePage(page).open()
        """
        log.info("🏠 Opening Home Page")
        self.navigate()  # navigate() with no args → base URL from config
        return self

    # ── Popup / Banner Handling ────────────────────────────────────────────────

    def dismiss_popups(self) -> "HomePage":
        """
        Dismiss any popups that may appear on page load.
        Call this at the START of tests to ensure clean state.

        Handles:
          - Cookie consent banners
          - Email subscription modals
          - Any overlay blocking interaction

        Uses try/except internally — safe if no popups present.
        """
        log.info("🚫 Dismissing any popups...")

        # Cookie banner — usually appears first visit
        self.dismiss_popup_if_present(LOC.COOKIE_ACCEPT_BTN, "Cookie Banner")

        # Email signup popup — sometimes triggers after a few seconds
        # wait a moment for it to appear before dismissing
        self.page.wait_for_timeout(1500)  # 1.5s — not a sleep, just polite wait for popup
        self.dismiss_popup_if_present(LOC.EMAIL_POPUP_CLOSE, "Email Popup")

        return self

    # ── Search Actions ─────────────────────────────────────────────────────────

    def search(self, keyword: str) -> "HomePage":
        """
        Enter a search term and submit the search.

        This method handles the full search flow:
        1. Click the search bar (focuses it)
        2. Clear any existing text
        3. Type the search keyword
        4. Press Enter OR click the search button

        Args:
            keyword: Search term to enter (e.g., "round plates", "wine glasses")

        Returns:
            self — the search results page is handled by SearchPage
            (conftest provides SearchPage separately)

        Example in test:
            home.search("dinner plates")
            # Then: results = SearchPage(page)  ← test switches to SearchPage
        """
        log.info(f"🔍 Searching for: '{keyword}'")

        # Use retry wrapper — search bar can be temporarily covered by popup
        self.waits.wait_and_retry(
            action=lambda: self.actions.click(self.search_bar, "Search Bar"),
            description="click search bar",
            retries=3
        )

        self.actions.fill(self.search_bar, keyword, "Search Bar")

        # Press Enter — most reliable way to submit search
        # Alternative: self.actions.click(self.search_button, "Search Button")
        self.actions.press_key(self.search_bar, "Enter", "Search Bar")

        # Wait for navigation to search results page
        self.waits.wait_for_url_contains("/search", timeout_ms=10000)
        log.info(f"✅ Search submitted for: '{keyword}'")

        return self

    def search_and_clear(self, keyword: str) -> "HomePage":
        """
        Search using the type-slowly approach — triggers autocomplete suggestions.
        Use this to test the search autocomplete/typeahead feature.
        """
        log.info(f"🔍 Typing slowly for autocomplete: '{keyword}'")
        self.actions.click(self.search_bar, "Search Bar")
        self.actions.type_slowly(self.search_bar, keyword, "Search Bar", delay_ms=80)
        return self

    # ── Navigation Actions ─────────────────────────────────────────────────────

    def click_logo(self) -> "HomePage":
        """Click the site logo — should navigate back to homepage."""
        log.info("🖱️  Clicking site logo")
        self.actions.click(self.logo, "Site Logo")
        return self

    def click_cart(self) -> "HomePage":
        """Click the cart icon to open the mini-cart or go to cart page."""
        log.info("🛒 Clicking cart icon")
        self.actions.click(self.cart_icon, "Cart Icon")
        return self

    def click_nav_item(self, item_text: str) -> "HomePage":
        """
        Click a top-level navigation menu item by its visible text.

        Args:
            item_text: Exact or partial text of the nav item (e.g., "Dinnerware")
        """
        log.info(f"🖱️  Clicking nav item: '{item_text}'")
        nav_item = self.locate_by_text(item_text)
        self.actions.click(nav_item, f"Nav: {item_text}")
        return self

    def hover_nav_item(self, item_text: str) -> "HomePage":
        """
        Hover over a nav item to open its mega-menu dropdown.
        Use before clicking a sub-menu item.
        """
        log.info(f"🖱️  Hovering nav item: '{item_text}'")
        nav_item = self.locate_by_text(item_text)
        self.actions.hover(nav_item, f"Nav: {item_text}")
        return self

    def click_category_card(self, category_name: str) -> "HomePage":
        """
        Click a category card by its name.

        Args:
            category_name: Name of the category visible on the card
        """
        log.info(f"🖱️  Clicking category: '{category_name}'")
        card = self.locate(LOC.CATEGORY_CARDS).filter(has_text=category_name)
        self.actions.click(card, f"Category: {category_name}")
        return self

    # ── Data Getters ───────────────────────────────────────────────────────────

    def get_cart_count(self) -> int:
        """
        Get the number displayed on the cart badge.

        Returns:
            Cart item count (0 if badge not visible or empty)
        """
        try:
            if self.cart_count.is_visible():
                text = self.actions.get_text(self.cart_count, "Cart Count")
                return int(text.strip()) if text.strip().isdigit() else 0
        except Exception:
            pass
        return 0

    def get_featured_product_names(self) -> list[str]:
        """
        Get all featured product names visible on the homepage.

        Returns:
            List of product title strings
        """
        log.info("📋 Getting all featured product names")
        titles = self.locate(LOC.FEATURED_PRODUCT_TITLE)
        count = titles.count()
        names = [titles.nth(i).inner_text().strip() for i in range(count)]
        log.debug(f"Found {count} featured products: {names[:3]}...")
        return names

    def get_category_names(self) -> list[str]:
        """Get all category card titles visible on homepage."""
        titles = self.locate(LOC.CATEGORY_CARD_TITLE)
        return [titles.nth(i).inner_text().strip() for i in range(titles.count())]

    # ── Visibility Checks ──────────────────────────────────────────────────────

    def is_logo_visible(self) -> bool:
        """Returns True if the site logo is visible in the header."""
        return self.actions.is_visible(self.logo, "Logo")

    def is_search_bar_visible(self) -> bool:
        """Returns True if the search input is visible."""
        return self.actions.is_visible(self.search_bar, "Search Bar")

    def is_hero_banner_visible(self) -> bool:
        """Returns True if the hero banner/carousel is visible."""
        return self.actions.is_visible(self.hero_banner, "Hero Banner")

    def is_footer_visible(self) -> bool:
        """Returns True if the page footer is visible."""
        # Footer needs scrolling to be in viewport
        self.js.scroll_to_bottom()
        return self.actions.is_visible(self.footer, "Footer")

    # ── Newsletter ────────────────────────────────────────────────────────────

    def subscribe_newsletter(self, email: str) -> "HomePage":
        """
        Subscribe to the newsletter via the footer form.

        Args:
            email: Email address to subscribe
        """
        log.info(f"📧 Subscribing newsletter with: {email}")
        self.js.scroll_to_bottom()  # Footer is off-screen initially

        email_input = self.locate(LOC.NEWSLETTER_EMAIL_INPUT)
        self.actions.fill(email_input, email, "Newsletter Email")

        submit_btn = self.locate(LOC.NEWSLETTER_SUBMIT)
        self.actions.click(submit_btn, "Newsletter Submit")

        return self
