# ============================================================
# locators/search_page_locators.py — Search Results Page Selectors
#
# This covers both:
#   1. Search Results Page (/search?q=...)
#   2. Category/Product Listing Page (PLP) (/plates/, /glasses/, etc.)
# They share most of the same layout and locators.
# ============================================================

from typing import Callable


class SearchPageLocators:
    """
    Selectors for the Search Results / Product Listing Page.

    DYNAMIC LOCATORS:
    Some locators depend on runtime values (product names, filter labels).
    These are class methods that RETURN a selector string with the value
    interpolated — not static strings.

    Example:
        # Static: same selector every time
        PRODUCT_CARDS = ".product-card"

        # Dynamic: selector depends on a product name
        def product_by_name(name): return f".product-card:has-text('{name}')"
    """

    # ── Search / Results Header ────────────────────────────────────────────────

    SEARCH_RESULTS_HEADING = "h1.page-heading, h1[data-title], .search-results-title"
    """'Results for "plates"' heading at the top of search results"""

    RESULTS_COUNT = ".search-results-count, [data-result-count], .productCount"
    """Text showing how many results were found (e.g., '24 results')"""

    NO_RESULTS_MESSAGE = ".no-results, .search-no-results, [data-no-results]"
    """Message shown when search returns zero results"""

    # ── Product Grid ───────────────────────────────────────────────────────────

    PRODUCT_CARDS = ".productGrid .product, .product-grid .card, [data-product-card]"
    """All product cards in the listing grid"""

    PRODUCT_CARD_TITLE = ".card-title, .product-name a, [data-product-title]"
    """Product name/title within a card"""

    PRODUCT_CARD_PRICE = ".price--withoutTax, .card-text--price, [data-product-price]"
    """Price display within a product card"""

    PRODUCT_CARD_IMAGE = ".card-image img, .product-card img[src]"
    """Product image within a card"""

    PRODUCT_CARD_QUICK_ADD = ".card-button--quickAdd, [data-quick-add], .quickView-button"
    """Quick add to cart button (appears on hover)"""

    PRODUCT_CARD_WISHLIST = ".wishlist-icon, [data-wishlist-add]"
    """Wishlist/save button on product cards"""

    # ── Sorting ───────────────────────────────────────────────────────────────

    SORT_DROPDOWN = "select#sort, select[name='sort'], .sort-select"
    """Sort by dropdown (Featured, Price Low-High, etc.)"""

    SORT_OPTION_FEATURED = "select#sort option[value='featured']"
    """'Featured' sort option"""

    SORT_OPTION_PRICE_ASC = "select#sort option[value='price_asc']"
    """Price: Low to High sort option"""

    SORT_OPTION_PRICE_DESC = "select#sort option[value='price_desc']"
    """Price: High to Low sort option"""

    # ── Filtering ─────────────────────────────────────────────────────────────

    FILTER_SIDEBAR = ".facets, .filter-sidebar, [data-facets]"
    """Left sidebar containing all filter options"""

    FILTER_SECTION_HEADINGS = ".facet-title, .filter-section h3"
    """Individual filter category headings (Brand, Price, Material...)"""

    FILTER_CHECKBOXES = ".facet-label input[type='checkbox'], .filter-option input"
    """All filter checkbox inputs in the sidebar"""

    ACTIVE_FILTERS = ".facet-tag, .active-filter, [data-active-filter]"
    """Currently applied filter tags (shown at top of results)"""

    CLEAR_ALL_FILTERS = "a[href*='clearFacets'], .clear-filters, [data-clear-filters]"
    """'Clear All' button to remove all active filters"""

    PRICE_RANGE_MIN = "input[name='min_price'], .price-filter-min"
    """Minimum price range input"""

    PRICE_RANGE_MAX = "input[name='max_price'], .price-filter-max"
    """Maximum price range input"""

    # ── Pagination ────────────────────────────────────────────────────────────

    PAGINATION = ".pagination, [data-pagination], nav[aria-label='pagination']"
    """Pagination navigation container"""

    PAGINATION_NEXT = ".pagination-next a, [aria-label='Next page']"
    """'Next page' link in pagination"""

    PAGINATION_PREV = ".pagination-prev a, [aria-label='Previous page']"
    """'Previous page' link in pagination"""

    PAGINATION_PAGE_NUMS = ".pagination-item a, .page-item a"
    """Individual page number links"""

    LOAD_MORE_BUTTON = ".load-more, button[data-load-more], [data-infinite-scroll-btn]"
    """'Load more products' button (alternative to pagination)"""

    # ── Loading States ────────────────────────────────────────────────────────

    LOADING_SPINNER = ".loading-overlay, .spinner, [data-loading]"
    """Loading indicator shown while results fetch"""

    SKELETON_CARDS = ".skeleton-card, .loading-placeholder"
    """Skeleton placeholder cards during initial load"""

    # ── Dynamic Locator Methods ────────────────────────────────────────────────
    # These return selector STRINGS — use them with page.locator(...)
    #
    # WHY METHODS INSTEAD OF F-STRINGS EVERYWHERE?
    #   Centralized: locator logic stays in locators/, not scattered in page files
    #   Readable: method name documents intent
    #   Safe: one place to fix if selector pattern changes

    @staticmethod
    def product_by_name(product_name: str) -> str:
        """
        CSS selector for a product card containing specific text.

        Playwright's :has-text() is a CSS extension that matches elements
        containing the given text (case-insensitive, substring match).

        Example:
            locator = page.locator(SearchPageLocators.product_by_name("Round Plate"))
            locator.click()
        """
        return f".productGrid .product:has-text('{product_name}')"

    @staticmethod
    def filter_option_by_label(label: str) -> str:
        """
        CSS selector for a specific filter checkbox by its visible label.

        Example:
            selector = SearchPageLocators.filter_option_by_label("Porcelain")
            page.locator(selector).check()
        """
        return f".facet-label:has-text('{label}') input[type='checkbox']"

    @staticmethod
    def pagination_page_by_number(page_num: int) -> str:
        """
        CSS selector for a specific page number in pagination.

        Example:
            page.locator(SearchPageLocators.pagination_page_by_number(3)).click()
        """
        return f".pagination-item a:has-text('{page_num}')"

    @staticmethod
    def sort_option_by_text(option_text: str) -> str:
        """
        Select element option by visible text.

        Example:
            page.locator(SearchPageLocators.sort_option_by_text("Price: Low - High"))
        """
        return f"select#sort option:has-text('{option_text}')"
