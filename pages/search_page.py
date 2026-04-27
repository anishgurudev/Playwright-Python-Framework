# ============================================================
# pages/search_page.py — Search Results / Product Listing Page Object
# Equivalent to SearchListPage.java in the Java framework
#
# COVERS:
#   - Search results page (/search?q=...)
#   - Product category listing pages (/plates/, /glasses/, etc.)
#   Both use the same layout — one Page Object handles both.
# ============================================================

from typing import Optional
from playwright.sync_api import Page

from base.base_page import BasePage
from locators.search_page_locators import SearchPageLocators
from utils.logger import log

LOC = SearchPageLocators  # Shorthand alias


class SearchPage(BasePage):
    """
    Page Object for Search Results and Product Listing Pages.

    Tests navigate here after performing a search on HomePage
    or clicking a category navigation link.
    """

    def __init__(self, page: Page):
        super().__init__(page)

        # ── Locators ──────────────────────────────────────────────────────────
        # Static locators stored as attributes
        # Dynamic locators (product-specific) use LOC static methods in methods below

        self.results_heading = self.locate(LOC.SEARCH_RESULTS_HEADING)
        self.results_count = self.locate(LOC.RESULTS_COUNT)
        self.product_cards = self.locate(LOC.PRODUCT_CARDS)
        self.no_results_msg = self.locate(LOC.NO_RESULTS_MESSAGE)
        self.sort_dropdown = self.locate(LOC.SORT_DROPDOWN)
        self.filter_sidebar = self.locate(LOC.FILTER_SIDEBAR)
        self.active_filters = self.locate(LOC.ACTIVE_FILTERS)
        self.clear_filters_btn = self.locate(LOC.CLEAR_ALL_FILTERS)
        self.pagination = self.locate(LOC.PAGINATION)
        self.next_page_btn = self.locate(LOC.PAGINATION_NEXT)
        self.prev_page_btn = self.locate(LOC.PAGINATION_PREV)
        self.loading_spinner = self.locate(LOC.LOADING_SPINNER)

    # ── Page State ─────────────────────────────────────────────────────────────

    def wait_for_results(self, expected_min: int = 1) -> "SearchPage":
        """
        Wait until at least `expected_min` product cards are visible.

        WHEN TO USE: Call this right after navigation to ensure results
        have loaded before interacting or asserting.

        Args:
            expected_min: Minimum number of products expected (default 1)
        """
        log.info(f"⏳ Waiting for at least {expected_min} product(s) to load...")

        # First: wait for the spinner/loader to disappear
        self.waits.wait_for_spinner_to_disappear(LOC.LOADING_SPINNER)

        # Then: wait for at least one product card to appear
        # We use wait_for_visible on the first card rather than exact count
        # (count varies by search term, we just want any results)
        self.waits.wait_and_retry(
            action=lambda: self.waits.wait_for_attached(
                self.product_cards.first,
                description="first product card"
            ),
            description=f"wait for {expected_min}+ results",
            retries=3
        )

        actual = self.get_product_count()
        log.info(f"✅ {actual} product(s) loaded")
        return self

    # ── Product Card Actions ───────────────────────────────────────────────────

    def get_product_count(self) -> int:
        """
        Count how many product cards are currently visible on the page.

        Returns:
            Integer count (0 if no results)
        """
        count = self.product_cards.count()
        log.debug(f"🔢 Product count on page: {count}")
        return count

    def get_product_names(self) -> list[str]:
        """
        Get all product names (titles) from the current listing.

        Returns:
            List of product title strings in display order
        """
        log.info("📋 Getting all product names")
        titles = self.locate(LOC.PRODUCT_CARD_TITLE)
        count = titles.count()
        names = [titles.nth(i).inner_text().strip() for i in range(count)]
        log.debug(f"Products: {names[:5]}...")  # Log first 5
        return names

    def get_product_prices(self) -> list[str]:
        """
        Get all product prices as strings (e.g., ['$12.99', '$24.50']).

        Returns:
            List of price strings (may include currency symbols)
        """
        prices = self.locate(LOC.PRODUCT_CARD_PRICE)
        return [prices.nth(i).inner_text().strip() for i in range(prices.count())]

    def click_product_by_index(self, index: int = 0) -> "SearchPage":
        """
        Click a product card by its position in the list (0-based).

        Args:
            index: 0 = first product, 1 = second, etc.
        """
        log.info(f"🖱️  Clicking product at index {index}")
        self.actions.click(
            self.product_cards.nth(index),
            f"Product card #{index}"
        )
        return self

    def click_product_by_name(self, product_name: str) -> "SearchPage":
        """
        Click a specific product by its exact or partial name.

        Uses the dynamic locator from SearchPageLocators to find a product
        card containing the given text, then clicks it.

        Args:
            product_name: Full or partial product name to match
        """
        log.info(f"🖱️  Clicking product: '{product_name}'")

        # Use dynamic locator method from locators package
        selector = LOC.product_by_name(product_name)

        self.waits.wait_and_retry(
            action=lambda: self.actions.click(
                self.locate(selector),
                f"Product: {product_name}"
            ),
            description=f"click product '{product_name}'",
            retries=3
        )
        return self

    def hover_product_and_quick_add(self, index: int = 0) -> "SearchPage":
        """
        Hover a product card to reveal Quick Add button, then click it.

        Many e-commerce sites hide the Add to Cart button until hover.
        This method handles that hover → reveal → click pattern.
        """
        log.info(f"🖱️  Quick-adding product at index {index}")
        card = self.product_cards.nth(index)

        # Hover to reveal the Quick Add button
        self.actions.hover(card, f"Product card #{index}")

        # Quick Add button now should be visible
        quick_add = self.locate(LOC.PRODUCT_CARD_QUICK_ADD).nth(index)

        # Use retry in case hover effect animation takes time
        self.waits.wait_and_retry(
            action=lambda: self.actions.click(quick_add, "Quick Add Button"),
            description="click quick add after hover",
            retries=3,
            delay_ms=300
        )
        return self

    # ── Sorting ────────────────────────────────────────────────────────────────

    def sort_by(self, option_label: str) -> "SearchPage":
        """
        Sort results by selecting a sort option from the dropdown.

        Args:
            option_label: Visible text of the option (e.g., 'Price: Low - High')
        """
        log.info(f"📋 Sorting by: '{option_label}'")
        self.actions.select_option_by_label(
            self.sort_dropdown,
            option_label,
            "Sort Dropdown"
        )
        # Wait for results to reload after sort change
        self.waits.wait_for_spinner_to_disappear(LOC.LOADING_SPINNER)
        return self

    # ── Filtering ──────────────────────────────────────────────────────────────

    def apply_filter(self, filter_label: str) -> "SearchPage":
        """
        Apply a filter by checking its checkbox in the sidebar.

        Args:
            filter_label: Visible text of the filter option (e.g., 'Porcelain', 'White')
        """
        log.info(f"🔽 Applying filter: '{filter_label}'")

        # Use dynamic locator that targets the checkbox next to the label text
        selector = LOC.filter_option_by_label(filter_label)
        filter_checkbox = self.locate(selector)

        # Scroll filter into view — sidebar may require scrolling
        self.js.scroll_to_element(filter_checkbox, f"Filter: {filter_label}")

        # Check the checkbox (idempotent — safe if already checked)
        filter_checkbox.check(timeout=self._timeout)

        # Wait for results to update after filter applied
        self.waits.wait_for_spinner_to_disappear(LOC.LOADING_SPINNER)
        log.info(f"✅ Filter applied: '{filter_label}'")
        return self

    def clear_all_filters(self) -> "SearchPage":
        """Remove all currently applied filters and return to unfiltered results."""
        log.info("🧹 Clearing all filters")

        if self.active_filters.count() > 0:
            self.actions.click(self.clear_filters_btn, "Clear All Filters")
            self.waits.wait_for_spinner_to_disappear(LOC.LOADING_SPINNER)
            log.info("✅ All filters cleared")
        else:
            log.debug("ℹ️  No active filters to clear")

        return self

    def get_active_filter_names(self) -> list[str]:
        """Returns list of currently applied filter names (tag text)."""
        return [
            self.active_filters.nth(i).inner_text().strip()
            for i in range(self.active_filters.count())
        ]

    # ── Pagination ─────────────────────────────────────────────────────────────

    def go_to_next_page(self) -> "SearchPage":
        """Click 'Next' in pagination to load the next set of results."""
        log.info("➡️  Going to next page")
        self.actions.click(self.next_page_btn, "Next Page")
        self.wait_for_results()
        return self

    def go_to_page(self, page_num: int) -> "SearchPage":
        """
        Click a specific page number in the pagination bar.

        Args:
            page_num: Page number to navigate to (1-based)
        """
        log.info(f"📄 Going to page {page_num}")
        selector = LOC.pagination_page_by_number(page_num)
        self.actions.click(self.locate(selector), f"Page {page_num}")
        self.wait_for_results()
        return self

    # ── Assertions Helpers (return data for test to assert) ────────────────────
    # These return data — the TEST does the assertion (assert statement)
    # Page Objects should NOT contain assert statements

    def get_results_heading_text(self) -> str:
        """Returns the search results heading text (e.g., 'Results for "plates"')."""
        return self.actions.get_text(self.results_heading, "Results Heading")

    def get_results_count_text(self) -> str:
        """Returns the raw count text (e.g., '24 results found')."""
        return self.actions.get_text(self.results_count, "Results Count")

    def has_no_results(self) -> bool:
        """Returns True if the 'no results' message is visible."""
        return self.actions.is_visible(self.no_results_msg, "No Results Message")

    def is_pagination_visible(self) -> bool:
        """Returns True if pagination controls are visible on the page."""
        return self.actions.is_visible(self.pagination, "Pagination")
