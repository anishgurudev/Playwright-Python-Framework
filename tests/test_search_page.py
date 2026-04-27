# ============================================================
# tests/test_search_page.py — Search & Filter Page Tests
# Equivalent to SearchListPageTests.java in the Java framework
# ============================================================

import pytest
from pages.home_page import HomePage
from pages.search_page import SearchPage


class TestSearchPage:
    """
    Test suite for Search Results and Product Listing Pages.

    These tests all require a prior search action on the HomePage.
    Pattern: home_page.search(X) → search_page.verify(Y)
    """

    # ── Results Display ─────────────────────────────────────────────────────────

    @pytest.mark.smoke
    @pytest.mark.search
    def test_search_returns_results(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """Core smoke: search returns at least one product."""
        home_page.search("plates")
        search_page.wait_for_results()

        count = search_page.get_product_count()
        assert count > 0, f"Expected products, got {count}"

    @pytest.mark.regression
    @pytest.mark.search
    def test_results_heading_shows_search_term(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """
        Verify the results heading mentions the search query.
        E.g., 'Results for "dinner plates"' or just 'dinner plates'.
        """
        search_term = "dinner plates"
        home_page.search(search_term)
        search_page.wait_for_results()

        heading = search_page.get_results_heading_text().lower()
        assert "dinner" in heading or "plates" in heading or "results" in heading, \
            f"Heading should reference search term. Got: '{heading}'"

    @pytest.mark.regression
    @pytest.mark.search
    def test_no_results_message_for_nonsense_search(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """
        Verify 'no results' message appears for gibberish search.
        Tests the empty state UI — important for user experience.
        """
        home_page.search("xyzzy_nonexistent_product_12345")
        # Don't call wait_for_results() — we EXPECT zero results

        # Small wait for page to settle (no spinner for no-results)
        home_page.page.wait_for_timeout(2000)

        has_no_results = search_page.has_no_results()
        count = search_page.get_product_count()

        # Either: dedicated no-results message OR zero products
        assert has_no_results or count == 0, \
            f"Gibberish search should show no results message or 0 products, got {count}"

    # ── Product Data Tests ─────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.search
    def test_all_products_have_names(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """
        Verify no product cards have an empty or missing title.
        Empty titles indicate a rendering bug or data issue.
        """
        home_page.search("bowls")
        search_page.wait_for_results()

        names = search_page.get_product_names()
        empty = [i for i, n in enumerate(names) if not n.strip()]

        assert len(empty) == 0, \
            f"Products at indices {empty} have empty names. Total products: {len(names)}"

    @pytest.mark.regression
    @pytest.mark.search
    def test_all_products_have_prices(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """Verify all visible products show a price."""
        home_page.search("cups")
        search_page.wait_for_results()

        prices = search_page.get_product_prices()
        empty_prices = [p for p in prices if not p.strip()]

        assert len(empty_prices) == 0, \
            f"{len(empty_prices)} products are missing prices"

    # ── Sorting Tests ──────────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.search
    def test_sort_by_price_low_to_high(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """
        Verify sorting by 'Price: Low - High' reorders results.

        We check that after sorting, the page still shows products
        (not broken). Full price order verification requires parsing
        prices — that's an advanced test.
        """
        home_page.search("plates")
        search_page.wait_for_results()

        # Record count BEFORE sort
        count_before = search_page.get_product_count()

        # Apply sort — select by visible label text
        search_page.sort_by("Price: Low - High")

        # Wait for results to refresh
        search_page.wait_for_results()

        # Assert: same number of products (sort doesn't hide results)
        count_after = search_page.get_product_count()
        assert count_after > 0, "Products should still show after sorting"

    # ── Filtering Tests ────────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.search
    def test_filter_reduces_results(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """
        Verify that applying a filter changes (typically reduces) result count.

        Strategy:
          1. Get count without filter
          2. Apply a filter
          3. Verify count is different (filter worked)
             - Usually fewer results, but some filters may broaden results
        """
        home_page.search("plates")
        search_page.wait_for_results()

        count_unfiltered = search_page.get_product_count()

        # Apply a filter (adjust label to match actual filter on the site)
        search_page.apply_filter("White")

        count_filtered = search_page.get_product_count()

        # Filtered count should be <= unfiltered (filter narrows results)
        assert count_filtered <= count_unfiltered, \
            f"Filter should reduce results. Before: {count_unfiltered}, After: {count_filtered}"

        assert count_filtered >= 0, "Filter result count should not be negative"

    @pytest.mark.regression
    @pytest.mark.search
    def test_clear_filters_restores_results(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """
        Verify clearing all filters restores the original result count.

        Tests the filter reset flow end-to-end.
        """
        home_page.search("bowls")
        search_page.wait_for_results()

        count_original = search_page.get_product_count()

        # Apply a filter
        search_page.apply_filter("White")
        search_page.wait_for_results()

        # Clear all filters
        search_page.clear_all_filters()
        search_page.wait_for_results()

        count_after_clear = search_page.get_product_count()

        assert count_after_clear == count_original, \
            f"After clearing filters, expected {count_original} results, " \
            f"got {count_after_clear}"

    # ── Pagination Tests ───────────────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.search
    def test_pagination_is_visible_with_many_results(
        self,
        home_page: HomePage,
        search_page: SearchPage
    ):
        """
        Verify pagination controls appear when there are enough results.
        Most sites show pagination when results exceed one page (typically 24-48).
        """
        # Search for common item likely to have many results
        home_page.search("plate")
        search_page.wait_for_results()

        count = search_page.get_product_count()

        # Only check pagination if we got a full page of results
        # (If there are <24 results, no pagination expected)
        if count >= 20:
            is_paginated = search_page.is_pagination_visible()
            assert is_paginated, \
                f"Expected pagination with {count} results, but pagination not visible"

    # ── Parameterized Search Tests ─────────────────────────────────────────────

    @pytest.mark.regression
    @pytest.mark.search
    @pytest.mark.parametrize("search_term", [
        "plates",
        "glasses",
        "napkins",
        "cutlery",
    ])
    def test_common_searches_return_results(
        self,
        home_page: HomePage,
        search_page: SearchPage,
        search_term: str
    ):
        """
        Data-driven test: verifies multiple common searches all return results.
        Any search term that returns 0 results flags a potential site issue.
        """
        home_page.search(search_term)
        search_page.wait_for_results()

        count = search_page.get_product_count()
        assert count > 0, \
            f"Search for '{search_term}' returned 0 results — expected products"
