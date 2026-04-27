# ============================================================
# tests/test_home_page.py — Home Page Test Cases
# Equivalent to HomePageTests.java in the Java framework
#
# RULES FOR TEST FILES:
#   ✓ Tests ONLY contain assertions (assert statements)
#   ✓ All UI actions go through Page Object methods
#   ✓ No raw Playwright calls (page.locator, page.click) in tests
#   ✓ Each test is independent — no shared state between tests
#   ✓ Tests follow: Arrange → Act → Assert pattern
#
# FIXTURES AVAILABLE (auto-injected by conftest.py):
#   home_page   → HomePage instance, already on homepage, popups dismissed
#   search_page → SearchPage instance (unnavigated)
#   page        → Raw Playwright Page (for special cases)
# ============================================================

import pytest
from pages.home_page import HomePage
from pages.search_page import SearchPage


class TestHomePage:
    """
    Test suite for the Home Page.

    Class grouping keeps related tests together and allows
    pytest -k "TestHomePage" to run only this group.

    No __init__ needed — pytest handles class instantiation.
    """

    # ── Smoke Tests ─────────────────────────────────────────────────────────────
    # These run on every deployment to verify core functionality

    @pytest.mark.smoke
    @pytest.mark.homepage
    def test_logo_is_visible(self, home_page: HomePage):
        """
        Verify the site logo is visible on the homepage.

        WHAT WE'RE TESTING: Page renders and logo element exists.
        If this fails, the entire site may be down.
        """
        # ARRANGE: home_page fixture already navigated and dismissed popups

        # ACT: Check visibility (returns bool, no side effects)
        is_visible = home_page.is_logo_visible()

        # ASSERT: Clear, descriptive failure message
        assert is_visible, "Site logo should be visible on the homepage"

    @pytest.mark.smoke
    @pytest.mark.homepage
    def test_search_bar_is_visible(self, home_page: HomePage):
        """Verify the search bar is present and accessible."""
        assert home_page.is_search_bar_visible(), \
            "Search bar should be visible in the header"

    @pytest.mark.smoke
    @pytest.mark.homepage
    def test_hero_banner_is_displayed(self, home_page: HomePage):
        """Verify the hero carousel/banner section renders on load."""
        assert home_page.is_hero_banner_visible(), \
            "Hero banner should be visible below the navigation"

    @pytest.mark.smoke
    @pytest.mark.homepage
    def test_page_title_contains_brand(self, home_page: HomePage):
        """Verify the page <title> contains the brand name."""
        title = home_page.get_title()

        # Using 'in' for partial match — title format may vary
        assert "Restaurantware" in title or "Restaurant" in title, \
            f"Page title should contain brand name, got: '{title}'"

    # ── Navigation Tests ────────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.navigation
    def test_logo_click_returns_to_homepage(self, home_page: HomePage):
        """
        Verify clicking the logo navigates back to homepage.

        SCENARIO:
          1. Start on homepage
          2. Navigate away (to simulate user being on another page)
          3. Click logo
          4. Verify back on homepage
        """
        # Navigate away first
        home_page.navigate("/search?q=test")

        # Act: click logo
        home_page.click_logo()

        # Assert: should be back on homepage
        current_url = home_page.get_current_url()
        assert "search" not in current_url, \
            f"Logo click should return to homepage, but URL is: {current_url}"

    @pytest.mark.regression
    @pytest.mark.navigation
    def test_footer_is_visible_after_scroll(self, home_page: HomePage):
        """Verify the footer appears at the bottom of the page."""
        is_visible = home_page.is_footer_visible()
        assert is_visible, "Footer should be visible after scrolling to bottom"

    # ── Search Flow Tests ───────────────────────────────────────────────────────

    @pytest.mark.smoke
    @pytest.mark.search
    def test_search_navigates_to_results_page(self, home_page: HomePage):
        """
        Verify that submitting a search takes the user to the search results page.

        This is an END-TO-END smoke test covering:
          HomePage (type + submit) → SearchPage (URL verification)
        """
        # ACT: Perform search
        home_page.search("plates")

        # ASSERT: URL should contain search results path
        current_url = home_page.get_current_url()
        assert "search" in current_url or "plates" in current_url.lower(), \
            f"Search should redirect to results page. Current URL: {current_url}"

    @pytest.mark.regression
    @pytest.mark.search
    def test_search_results_show_products(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """
        Full integration test: search from home → verify results appear.

        Uses BOTH fixtures:
          home_page   → to perform the search action
          search_page → to verify the results page state
        """
        # ARRANGE + ACT
        home_page.search("wine glasses")

        # Wait for results to load on the search page
        search_page.wait_for_results(expected_min=1)

        # ASSERT
        count = search_page.get_product_count()
        assert count > 0, \
            f"Search for 'wine glasses' should return at least 1 result, got {count}"

    @pytest.mark.regression
    @pytest.mark.search
    def test_empty_search_does_not_crash(self, home_page: HomePage):
        """
        Verify submitting an empty search doesn't cause errors.
        Site should handle gracefully (show all products or error message).
        """
        home_page.search("")  # Empty string search

        # We just verify no crash — URL should still be valid
        current_url = home_page.get_current_url()
        assert current_url is not None and len(current_url) > 0, \
            "Empty search should not crash the page"

    # ── Featured Products Tests ─────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.homepage
    def test_featured_products_are_displayed(self, home_page: HomePage):
        """Verify featured products section shows at least one product."""
        product_names = home_page.get_featured_product_names()
        assert len(product_names) > 0, \
            "Homepage should display at least one featured product"

    @pytest.mark.regression
    @pytest.mark.homepage
    def test_featured_product_names_are_not_empty(self, home_page: HomePage):
        """Verify each featured product has a non-empty title."""
        names = home_page.get_featured_product_names()

        # Check every product name is non-empty (no rendering bugs)
        empty_names = [n for n in names if not n.strip()]
        assert len(empty_names) == 0, \
            f"Found {len(empty_names)} featured products with empty titles"

    # ── Cart Tests ──────────────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.cart
    def test_cart_count_is_zero_initially(self, home_page: HomePage):
        """Verify cart starts empty for a fresh browser session."""
        # Fresh context per test (scope=function in conftest) = empty cart
        count = home_page.get_cart_count()
        assert count == 0, \
            f"Cart should be empty at session start, got count: {count}"

    # ── Parameterized Tests ─────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.search
    @pytest.mark.parametrize("search_term,expected_in_url", [
        ("plates",        "plates"),
        ("wine glasses",  "wine"),
        ("napkins",       "napkins"),
    ])
    def test_search_term_appears_in_url(
        self,
        home_page: HomePage,
        search_term: str,
        expected_in_url: str
    ):
        """
        Parameterized test: multiple search terms, each checked against URL.

        Equivalent to @DataProvider in TestNG.
        Each row runs as a separate test case.

        Runs 3 tests:
          - test_search_term_appears_in_url[plates-plates]
          - test_search_term_appears_in_url[wine glasses-wine]
          - test_search_term_appears_in_url[napkins-napkins]
        """
        home_page.search(search_term)

        current_url = home_page.get_current_url().lower()
        assert expected_in_url.lower() in current_url, \
            f"URL should contain '{expected_in_url}' after searching '{search_term}'. " \
            f"URL: {current_url}"
