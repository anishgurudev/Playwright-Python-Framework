# 🎭 Playwright Python Automation Framework
### E-Commerce Web Testing | Beginner-Friendly Guide

> **Built for:** Restaurantware.com | **Stack:** Python + Playwright + pytest  
> **Pattern:** Page Object Model (POM) | **Style:** Mirrors Java/Selenium/TestNG architecture

---

## 📋 Table of Contents

1. [What is this framework?](#1-what-is-this-framework)
2. [How Playwright works — core concepts](#2-how-playwright-works--core-concepts)
3. [Project structure explained](#3-project-structure-explained)
4. [Setup from scratch](#4-setup-from-scratch)
5. [Show/hide browser UI](#5-showhide-browser-ui)
6. [Running tests](#6-running-tests)
7. [How to write a new test — step by step](#7-how-to-write-a-new-test--step-by-step)
8. [How fixtures work](#8-how-fixtures-work)
9. [Understanding locators](#9-understanding-locators)
10. [Smart waits & anti-flakiness](#10-smart-waits--anti-flakiness)
11. [Reports & screenshots](#11-reports--screenshots)
12. [Technology stack](#12-technology-stack)
13. [Quick reference cheatsheet](#13-quick-reference-cheatsheet)

---

## 1. What is this framework?

This framework **automates browser testing** of an e-commerce website. Instead of manually clicking through the site to check if things work, the framework does it automatically — opening a real browser, clicking buttons, typing into forms, and verifying results.

### Real-world analogy

Think of it like hiring a robot tester who:
- Opens Chrome
- Goes to `restaurantware.com`
- Searches for "plates"
- Counts the search results
- Checks that at least 1 result appeared
- Reports PASS or FAIL
- Takes a screenshot if something broke

This framework organises all those robot instructions in a clean, maintainable way.

### Why Playwright over Selenium?

| Selenium (Java framework)               | Playwright (this framework)                    |
|-----------------------------------------|------------------------------------------------|
| Manual waits required every time        | Auto-waits built into every action             |
| Elements go **stale** after DOM updates | Locators re-query DOM — **never stale**        |
| Separate WebDriver binary management    | Built-in browser install (`playwright install`)|
| Slower (external process)               | Faster (in-process communication)             |
| No built-in network intercept           | Intercept & mock network requests built-in     |

---

## 2. How Playwright works — core concepts

Understanding these 4 concepts will make everything else clear.

### 2.1 The Browser, Context, and Page hierarchy

```
Browser (Chrome/Firefox/WebKit)
  └── Context (like an incognito window — isolated session)
        └── Page (one browser tab)
              └── Locator (pointer to an element on the page)
```

**Browser** → The actual browser application  
**Context** → An isolated session (separate cookies, storage). Each test gets its own context = clean slate  
**Page** → One browser tab. This is what you interact with in tests  
**Locator** → A lazy pointer to an element — doesn't find it until you interact  

### 2.2 What makes Playwright special: Auto-waiting

In Selenium you had to write this every time:
```python
# SELENIUM — manual waiting (tedious, error-prone)
wait = WebDriverWait(driver, 10)
element = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".btn")))
element.click()
```

In Playwright you just write:
```python
# PLAYWRIGHT — auto-waits built in (clean and reliable)
page.locator(".btn").click()
# Playwright automatically waits for: visible + stable + enabled + not covered
```

Before every `.click()`, `.fill()`, `.hover()` etc., Playwright checks:
- ✅ Element exists in DOM
- ✅ Element is visible (not `display: none`)
- ✅ Element is not moving (no ongoing animation)
- ✅ Element is enabled (not `disabled` attribute)
- ✅ Element is not covered by another element

### 2.3 Locators are LAZY (no more stale elements)

In Selenium, `driver.find_element()` immediately queries the DOM and returns a `WebElement` object. If the DOM updates (React re-renders), that object goes stale and throws `StaleElementReferenceException`.

In Playwright, `page.locator()` returns a **Locator** — a description of how to find the element, not the element itself. Every time you interact with it, it re-queries the DOM fresh.

```python
# This locator is created instantly — NO DOM query happens yet
search_box = page.locator("input#search")

# DOM query happens HERE, right when you need it
search_box.fill("plates")   # ← queries DOM now
search_box.press("Enter")   # ← queries DOM again (fresh, never stale)
```

### 2.4 pytest fixtures — the dependency injection system

pytest fixtures are like **reusable setup blocks** that get injected into tests automatically. Instead of copying setup code into every test, you declare what you need as a parameter.

```python
# This is a fixture — defines a reusable thing
@pytest.fixture()
def home_page(page):
    hp = HomePage(page)  # Create page object
    hp.open()            # Navigate to homepage
    hp.dismiss_popups()  # Clear any banners
    return hp            # Hand it to the test

# This test RECEIVES the fixture — no setup code needed here
def test_logo_visible(home_page):   # ← pytest sees 'home_page', runs the fixture
    assert home_page.is_logo_visible()
```

pytest sees that `test_logo_visible` needs `home_page`, looks up the fixture, runs it, and passes the result as the `home_page` parameter. Magic? No — just clean design.

---

## 3. Project structure explained

```
playwright-python-framework/
│
├── 📁 base/
│   └── base_page.py          ← Parent class ALL page objects inherit from
│                               Provides: self.actions, self.waits, self.js, self.locate()
│
├── 📁 config/
│   ├── config.properties     ← Settings: browser, URL, timeouts, headless mode
│   └── config_reader.py      ← Python functions to READ those settings
│
├── 📁 locators/              ← WHERE elements are (CSS selectors only)
│   ├── home_page_locators.py
│   ├── search_page_locators.py
│   └── login_page_locators.py
│
├── 📁 pages/                 ← HOW to interact with elements (user actions)
│   ├── home_page.py
│   ├── search_page.py
│   └── login_page.py
│
├── 📁 tests/                 ← WHAT to verify (assertions only)
│   ├── test_home_page.py
│   ├── test_search_page.py
│   └── test_login_page.py
│
├── 📁 utils/                 ← Reusable helpers (the engine room)
│   ├── action_utils.py       ← click, fill, hover, get_text (all logged + retry)
│   ├── wait_utils.py         ← smart waits, retry wrapper, spinner dismissal
│   ├── js_utils.py           ← JavaScript interactions for stubborn elements
│   ├── screenshot_utils.py   ← capture screenshots (failure, element, full-page)
│   ├── data_utils.py         ← load JSON/CSV test data, generate random data
│   ├── email_utils.py        ← fetch OTP codes from email inbox
│   ├── exception_handler.py  ← safe_call, retry_on_error, @handle_exception
│   └── logger.py             ← coloured terminal + timestamped file logging
│
├── 📁 test_data/
│   └── testData.json         ← All test input values (emails, search terms, etc.)
│
├── 📁 reports/html/          ← HTML reports (auto-named with timestamp each run)
├── 📁 screenshots/failures/  ← Failure screenshots (auto-captured)
├── 📁 logs/                  ← Log files (auto-named with timestamp each run)
│
├── conftest.py               ← pytest fixtures + hooks + report naming
├── pytest.ini                ← pytest settings + marker registration
└── requirements.txt          ← All Python dependencies
```

### The three-layer separation (most important concept)

```
┌──────────────────────────────────────────────────────────┐
│  LOCATORS layer  — "WHERE is the element?"               │
│  home_page_locators.py: SEARCH_BAR = "input#search"      │
├──────────────────────────────────────────────────────────┤
│  PAGES layer     — "HOW do I use the element?"           │
│  home_page.py: def search(keyword): fill + press Enter   │
├──────────────────────────────────────────────────────────┤
│  TESTS layer     — "WHAT should be true?"                │
│  test_home_page.py: assert count > 0                     │
└──────────────────────────────────────────────────────────┘
```

**Why separate them?**  
If a developer renames a CSS class, you update **ONE locator file** — not 30 test files. If a business rule changes ("search should return at least 5 results"), you update **ONE test** — not the locator or page.

---

## 4. Setup from scratch

### Step 1 — Install Python
Download Python 3.10+ from https://python.org  
Verify: `python --version`

### Step 2 — Clone the repository
```bash
git clone <repository-url>
cd playwright-python-framework
```

### Step 3 — Create a virtual environment (recommended)
A virtual environment keeps project dependencies isolated from your system Python.
```bash
# Create it
python -m venv .venv

# Activate it
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# Your terminal should now show: (.venv) $
```

### Step 4 — Install Python dependencies
```bash
pip install -r requirements.txt
```

### Step 5 — Install Playwright browsers
This downloads Chromium, Firefox, and WebKit browser binaries:
```bash
playwright install
```

### Step 6 — Verify setup
```bash
# Run one quick test to confirm everything works
pytest tests/test_home_page.py::TestHomePage::test_page_title_contains_brand -v
```
You should see the browser open, navigate to restaurantware.com, and report PASSED.

---

## 5. Show/hide browser UI

By default the browser is **visible** (HEADLESS=false in config). There are 3 ways to control this:

### Option A — config.properties (permanent setting)
```properties
# config/config.properties

HEADLESS=false    ← browser window IS visible  (good for local development)
HEADLESS=true     ← browser is invisible       (good for CI/CD pipelines)
```

### Option B — CLI flag (one-off override)
```bash
pytest --headed              # Always shows browser, regardless of config
pytest                       # Uses config.properties HEADLESS setting
```

### Option C — slow motion (see what Playwright is doing step by step)
```properties
# config/config.properties
SLOW_MO=1000     ← 1000ms (1 second) pause between each action
SLOW_MO=0        ← full speed (default)
```

---

## 6. Running tests

### Basic runs
```bash
# Run ALL tests
pytest

# Run one specific test file
pytest tests/test_home_page.py

# Run one specific test by name
pytest tests/test_home_page.py::TestHomePage::test_logo_is_visible

# Run with visible browser
pytest --headed
```

### Filter by marker (like TestNG groups)
```bash
pytest -m smoke           # Fast sanity checks only (~5 min)
pytest -m regression      # Full suite (all tests)
pytest -m search          # Search-related tests only
pytest -m login           # Login/auth tests only
pytest -m "smoke and not slow"   # Combine markers
pytest -m "not wip"              # Skip work-in-progress tests
```

### Choose browser
```bash
pytest --browser chromium    # Chrome (default)
pytest --browser firefox     # Firefox
pytest --browser webkit      # Safari engine
```

### Combine options
```bash
pytest -m smoke --headed --browser firefox -v
#       ↑ marker  ↑ visible  ↑ browser      ↑ verbose output
```

### Parallel execution
```bash
pytest -n 4     # Run 4 tests simultaneously (requires pytest-xdist)
pytest -n auto  # Use all available CPU cores
```

### After a run — view the report
```bash
# Reports are in: reports/html/
# Filename example: test_report_Production_chromium_2024-06-15_14-30-00.html
# Open it in any browser — it contains pass/fail + screenshots for failures
```

---

## 7. How to write a new test — step by step

Let's say you want to test the **Product Detail Page** (when you click on a product).  
We'll build everything from scratch: locators → page object → test.

---

### Step 1 — Find the element selectors

Open Chrome DevTools (F12) on the product page.  
Right-click an element → Inspect → copy the CSS selector.  
Or use Playwright's codegen tool which auto-records selectors:

```bash
playwright codegen https://www.restaurantware.com
# A browser opens. Click elements and Playwright writes the selectors for you.
```

---

### Step 2 — Create the locators file

**File:** `locators/product_page_locators.py`

```python
# locators/product_page_locators.py
#
# RULES:
#   - Only selector STRINGS live here. No Playwright imports.
#   - Names are UPPER_SNAKE_CASE (constants)
#   - Group by page section

class ProductPageLocators:
    """All CSS selectors for the Product Detail Page."""

    # ── Product Info ──────────────────────────────────────────
    PRODUCT_TITLE   = "h1.productView-title"
    PRODUCT_PRICE   = ".price--withoutTax"
    PRODUCT_IMAGES  = ".productView-imageCarousel img"
    PRODUCT_DESCRIPTION = ".productView-description"
    STOCK_STATUS    = ".stock-status, [data-stock]"

    # ── Add to Cart ────────────────────────────────────────────
    QUANTITY_INPUT  = "input#qty[]"
    ADD_TO_CART_BTN = "#form-action-addToCart, button[data-action='add-to-cart']"
    ADD_TO_WISHLIST = ".wishlist-add-to, [data-wishlist-add]"

    # ── Success / Confirmation ─────────────────────────────────
    CART_PREVIEW    = ".previewCart, .cart-preview-dropdown"
    SUCCESS_TOAST   = ".alertBox--success, [data-alert='success']"
```

---

### Step 3 — Create the page object

**File:** `pages/product_page.py`

```python
# pages/product_page.py
#
# RULES:
#   - Only USER ACTIONS live here (click, fill, get data)
#   - No assert statements — tests do that
#   - Return `self` from action methods for chaining

from playwright.sync_api import Page
from base.base_page import BasePage
from locators.product_page_locators import ProductPageLocators

LOC = ProductPageLocators   # Shorthand alias


class ProductPage(BasePage):
    """Page Object for the Product Detail Page."""

    def __init__(self, page: Page):
        super().__init__(page)   # MUST call this — wires up all utilities

        # Store locators as instance variables (lazy — no DOM query yet)
        self.title_el      = self.locate(LOC.PRODUCT_TITLE)
        self.price_el      = self.locate(LOC.PRODUCT_PRICE)
        self.qty_input     = self.locate(LOC.QUANTITY_INPUT)
        self.add_to_cart   = self.locate(LOC.ADD_TO_CART_BTN)
        self.cart_preview  = self.locate(LOC.CART_PREVIEW)
        self.success_toast = self.locate(LOC.SUCCESS_TOAST)

    # ── Actions ────────────────────────────────────────────────

    def set_quantity(self, qty: int) -> "ProductPage":
        """Set the quantity before adding to cart."""
        self.actions.clear_and_fill(self.qty_input, str(qty), "Quantity Input")
        return self

    def click_add_to_cart(self) -> "ProductPage":
        """Click 'Add to Cart' and wait for confirmation."""
        self.actions.click(self.add_to_cart, "Add to Cart Button")
        # Wait for either the cart preview or success toast to appear
        self.waits.wait_and_retry(
            action=lambda: (
                self.cart_preview.is_visible() or self.success_toast.is_visible()
            ),
            description="cart confirmation appears",
            retries=5,
            delay_ms=800
        )
        return self

    # ── Data Getters (used by tests for assertions) ────────────

    def get_product_title(self) -> str:
        """Return the product title text."""
        return self.actions.get_text(self.title_el, "Product Title")

    def get_price(self) -> str:
        """Return the price as a string e.g. '$12.99'."""
        return self.actions.get_text(self.price_el, "Product Price")

    def is_add_to_cart_enabled(self) -> bool:
        """True if the Add to Cart button is clickable (not out of stock)."""
        return self.actions.is_enabled(self.add_to_cart, "Add to Cart Button")
```

---

### Step 4 — Add the fixture to conftest.py

Open `conftest.py` and add this fixture alongside the existing ones:

```python
# In conftest.py — add this fixture

from pages.product_page import ProductPage   # add to imports at top

@pytest.fixture()
def product_page(page: Page) -> ProductPage:
    """
    Provides a ProductPage instance (not pre-navigated).
    Tests navigate to a specific product URL themselves.
    """
    return ProductPage(page)
```

---

### Step 5 — Write the tests

**File:** `tests/test_product_page.py`

```python
# tests/test_product_page.py
#
# RULES:
#   - Tests ONLY contain assert statements + fixture calls
#   - No page.locator() or page.click() here — use page objects
#   - Each test is independent (no shared state)
#   - Follow: Arrange → Act → Assert

import pytest
from pages.home_page import HomePage
from pages.search_page import SearchPage
from pages.product_page import ProductPage


class TestProductPage:
    """Tests for the Product Detail Page."""

    @pytest.mark.smoke
    def test_product_title_is_not_empty(
        self,
        home_page: HomePage,       # ← fixture from conftest.py
        search_page: SearchPage,   # ← fixture from conftest.py
        product_page: ProductPage  # ← fixture from conftest.py
    ):
        """
        Verify a product detail page has a non-empty title.

        Flow: Home → search → click product → verify title
        """
        # ARRANGE + ACT
        home_page.search("plates")
        search_page.wait_for_results()
        search_page.click_product_by_index(0)   # Click first result

        # ASSERT
        title = product_page.get_product_title()
        assert len(title) > 0, "Product title should not be empty"

    @pytest.mark.regression
    def test_product_has_price(
        self,
        home_page: HomePage,
        search_page: SearchPage,
        product_page: ProductPage
    ):
        """Verify the product page displays a price."""
        home_page.search("wine glasses")
        search_page.wait_for_results()
        search_page.click_product_by_index(0)

        price = product_page.get_price()

        # Price should start with '$' and contain digits
        assert "$" in price, f"Price should contain '$', got: '{price}'"
        assert any(char.isdigit() for char in price), \
            f"Price should contain digits, got: '{price}'"

    @pytest.mark.regression
    def test_add_to_cart_button_is_enabled(
        self,
        home_page: HomePage,
        search_page: SearchPage,
        product_page: ProductPage
    ):
        """Verify the Add to Cart button is enabled on an in-stock product."""
        home_page.search("plates")
        search_page.wait_for_results()
        search_page.click_product_by_index(0)

        assert product_page.is_add_to_cart_enabled(), \
            "Add to Cart button should be enabled for an in-stock product"

    @pytest.mark.parametrize("search_term,expected_keyword", [
        ("round dinner plate", "plate"),
        ("champagne flute",    "champagne"),
        ("cocktail glass",     "glass"),
    ])
    def test_product_title_matches_search(
        self,
        home_page: HomePage,
        search_page: SearchPage,
        product_page: ProductPage,
        search_term: str,
        expected_keyword: str
    ):
        """
        Data-driven: search term should appear in product title.
        Runs once per row in @pytest.mark.parametrize.
        """
        home_page.search(search_term)
        search_page.wait_for_results()
        search_page.click_product_by_index(0)

        title = product_page.get_product_title().lower()
        assert expected_keyword.lower() in title, \
            f"Expected '{expected_keyword}' in title for search '{search_term}'. Got: '{title}'"
```

---

### Step 6 — Run your new tests

```bash
# Run all product page tests
pytest tests/test_product_page.py -v --headed

# Run just the smoke test
pytest tests/test_product_page.py::TestProductPage::test_product_title_is_not_empty --headed

# Run all smoke tests across the whole framework
pytest -m smoke --headed
```

---

## 8. How fixtures work

Fixtures are the framework's **dependency injection** system. Understanding them unlocks the whole framework.

### The fixture chain

```
pytest-playwright (built-in)      Our conftest.py (built on top)
─────────────────────────         ───────────────────────────────
browser  (session scope)    →     browser_type_launch_args  (sets headless, slow_mo)
  └── context (function)   →     browser_context_args       (sets viewport, locale)
        └── page (function) →    home_page  (navigates + dismisses popups)
                                 search_page (wraps page in SearchPage)
                                 login_page  (navigates to /login.php)
```

### Fixture scope

| Scope | Created | Destroyed | Use for |
|---|---|---|---|
| `session` | Once per run | End of run | Browser binary |
| `module` | Once per .py file | End of file | Shared login state |
| `function` | Before each test | After each test | Default — full isolation |

### Why each test gets a clean browser context

In `conftest.py`, `browser_context_args` has `scope="session"` (args are shared) but pytest-playwright creates a **new context** for each test (function scope). This means:
- ✅ Each test starts with empty cookies
- ✅ Each test starts with empty localStorage
- ✅ A login in test A never bleeds into test B
- ✅ Test order doesn't matter

### Requesting multiple fixtures in one test

```python
def test_search_results(
    home_page: HomePage,       # ← automatically navigates to homepage
    search_page: SearchPage    # ← same browser tab, no navigation
):
    # Both share the SAME `page` object underneath
    # home_page navigates, search_page just wraps the same tab
    home_page.search("plates")
    count = search_page.get_product_count()
    assert count > 0
```

---

## 9. Understanding locators

Locators are Playwright's way of pointing to elements. They are **lazy** — no DOM query happens until you call an action.

### Selector strategies (best to worst)

```python
# 1. BEST — data-testid (developers add these specifically for testing)
page.get_by_test_id("search-button")

# 2. GREAT — ARIA role (accessible, survives design changes)
page.get_by_role("button", name="Add to Cart")

# 3. GOOD — placeholder text (for input fields)
page.get_by_placeholder("Search products...")

# 4. OK — CSS selector with stable ID
page.locator("#search-input")
page.locator("input[name='search']")

# 5. RISKY — CSS class (changes with redesigns)
page.locator(".header__search-input")

# 6. LAST RESORT — XPath (brittle, hard to read)
page.locator("//input[@type='search']")
```

### Locator chaining and filtering

```python
# Find a product card that contains the text "Round Plate"
page.locator(".product-card").filter(has_text="Round Plate")

# Find the FIRST product card
page.locator(".product-card").first

# Find the THIRD product card (0-indexed)
page.locator(".product-card").nth(2)

# Count how many match
page.locator(".product-card").count()

# Find all matching texts
all_titles = page.locator(".product-title").all_inner_texts()
```

### Dynamic locators (in locators/ files)

When a selector depends on a runtime value, use a `@staticmethod`:

```python
# In locators/search_page_locators.py
class SearchPageLocators:

    # Static — same every time
    PRODUCT_CARDS = ".product-card"

    # Dynamic — depends on a product name passed at runtime
    @staticmethod
    def product_by_name(name: str) -> str:
        return f".product-card:has-text('{name}')"

# Usage in page object:
card = self.locate(LOC.product_by_name("Round Plate"))
card.click()
```

---

## 10. Smart waits & anti-flakiness

Flaky tests (sometimes pass, sometimes fail) are the biggest problem in automation. This framework has 3 layers of protection.

### Layer 1 — Playwright auto-wait (free, automatic)

Every action already waits. You don't write any wait code for basic interactions.

```python
# Playwright waits up to 30s for element to be visible, stable, enabled
locator.click()

# Playwright waits up to 30s for text to appear
locator.fill("search term")
```

### Layer 2 — Explicit waits for specific conditions

Use `self.waits.*` in page objects for conditions auto-wait can't handle:

```python
# Wait for a loading spinner to disappear before interacting
self.waits.wait_for_hidden(spinner_locator, description="Loading spinner")

# Wait for at least 5 products to appear after search
from playwright.sync_api import expect
expect(self.locate(".product-card")).to_have_count(5, timeout=10000)

# Wait for URL to change after form submit
self.waits.wait_for_url_contains("/search?q=")

# Wait for network to settle (after AJAX/API calls)
self.waits.wait_for_network_idle()

# Wait for text to update (e.g. cart count badge)
self.waits.wait_for_text_in_element(cart_badge, "3", description="Cart count = 3")
```

### Layer 3 — Retry wrapper for transient failures

Some elements are temporarily covered by animations or overlays. The retry wrapper catches these:

```python
# In a page object method:
def click_add_to_cart(self):
    self.waits.wait_and_retry(
        action=lambda: self.add_to_cart_btn.click(),
        description="Add to Cart button",
        retries=3,        # Try up to 3 times
        delay_ms=500      # Wait 500ms between attempts
    )
```

### What causes flakiness and how we handle it

| Problem | Example | Our Solution |
|---|---|---|
| Element not rendered yet | Products still loading | `wait_for_results()` |
| Spinner blocking element | Loading overlay covers button | `wait_for_spinner_to_disappear()` |
| Animation covering element | Drawer sliding in | `wait_and_retry()` |
| Network request pending | Filter AJAX still running | `wait_for_network_idle()` |
| Race condition on navigation | Page not fully loaded | `wait_for_url_contains()` |

### What to NEVER use

```python
# ❌ NEVER use time.sleep() — it always waits the full time, even if ready
import time
time.sleep(5)   # Wastes 5s even if element appeared after 0.5s

# ✅ USE explicit waits — return as soon as condition is met
self.waits.wait_for_visible(locator, timeout_ms=5000)
```

---

## 11. Reports & screenshots

### HTML Report

Every test run automatically generates a uniquely named report:

```
reports/html/test_report_Production_chromium_2024-06-15_14-30-00.html
                            ↑ env          ↑ browser     ↑ timestamp
```

Open in any browser. Contains:
- ✅ / ❌ Pass/fail status for each test
- ⏱️ Duration per test
- 📸 Inline failure screenshot (auto-attached)
- 🌍 Environment table (browser, URL, run time)

### Screenshots

Screenshots are captured **automatically on test failure** — no code needed.  
Saved to: `screenshots/failures/<test_name>_<timestamp>.png`

Manual screenshot from inside a test:
```python
def test_something(home_page, page):
    home_page.search("plates")
    page.screenshot(path="screenshots/manual/after_search.png")
```

Screenshot from a page object:
```python
# In any page object method:
self.screenshot("before_checkout")   # saves to screenshots/manual/
```

### Playwright Trace Viewer

When a test fails, a trace file is automatically saved (configured in `pytest.ini`).  
Open it in the Playwright Trace Viewer to see a full recording:

```bash
playwright show-trace reports/playwright-artifacts/<test-name>/trace.zip
```

The trace shows:
- Every action taken with timestamps
- DOM snapshots before and after each action
- Network requests and responses
- Console logs

---

## 12. Technology stack

| Layer | Tool | Version | Why |
|---|---|---|---|
| Language | Python | 3.10+ | Readable, fast to write |
| Browser automation | Playwright | 1.44 | Auto-wait, no staleness, fast |
| Test runner | pytest | 8.2 | Fixtures, markers, plugins |
| Playwright integration | pytest-playwright | 0.5 | Browser fixtures, CLI flags |
| HTML reports | pytest-html | 4.1 | Per-run timestamped reports |
| Logging | loguru | 0.7 | Coloured output, file rotation |
| Parallel runs | pytest-xdist | 3.5 | `pytest -n 4` |
| Retry failed tests | pytest-rerunfailures | 14 | `pytest --reruns 2` |

### Java → Playwright equivalents

| Java / Selenium | Python / Playwright |
|---|---|
| `driver.get(url)` | `page.goto(url)` |
| `driver.findElement(By.css(".btn"))` | `page.locator(".btn")` — lazy, never stale |
| `element.click()` | `locator.click()` — auto-waits |
| `element.sendKeys("text")` | `locator.fill("text")` |
| `element.getText()` | `locator.inner_text()` |
| `driver.findElements(by).size()` | `locator.count()` |
| `ExpectedConditions.visibilityOf(el)` | `locator.wait_for(state="visible")` |
| `Assert.assertEquals(a, b)` | `assert a == b, "message"` |
| `@BeforeMethod` | `@pytest.fixture()` |
| `@AfterMethod` | `yield` in fixture |
| `@Test(dataProvider="dp")` | `@pytest.mark.parametrize(...)` |
| `ExtentReports` | `pytest-html` |
| `Log4j2` | `loguru` |
| `RetryAnalyzer` | `pytest-rerunfailures` |

---

## 13. Quick reference cheatsheet

### Start a new feature — checklist

```
□ Add selectors to locators/<page>_locators.py
□ Add action methods to pages/<page>.py
□ Add fixture to conftest.py (if new page)
□ Write tests in tests/test_<page>.py
□ Mark each test with @pytest.mark.smoke or @pytest.mark.regression
□ Run: pytest tests/test_<page>.py --headed -v
```

### Common commands

```bash
# Run everything
pytest

# Run visible (see the browser)
pytest --headed

# Run one test
pytest tests/test_home_page.py::TestHomePage::test_logo_is_visible -v

# Run smoke tests only
pytest -m smoke

# Run with Firefox
pytest --browser firefox

# Run 4 tests in parallel
pytest -n 4

# Retry failures up to 2 times
pytest --reruns 2

# Generate Allure report
pytest --alluredir=reports/allure && allure serve reports/allure

# Record a slow-motion run (1s between actions)
# Set SLOW_MO=1000 in config.properties, then:
pytest --headed
```

### Common locator patterns

```python
# By CSS selector
self.locate("input#search")
self.locate(".product-card")
self.locate("[data-testid='add-to-cart']")

# By text
self.locate_by_text("Add to Cart")
self.locate_by_text("Plates", exact=True)

# By ARIA role
self.locate_by_role("button", "Submit")
self.locate_by_role("heading", "Search Results")

# By placeholder
self.locate_by_placeholder("Search products...")

# First / nth / last
self.locate(".card").first
self.locate(".card").nth(2)
self.locate(".card").last

# Filter by child text
self.locate(".card").filter(has_text="Porcelain")
```

### Common wait patterns

```python
# Wait for element to appear
self.waits.wait_for_visible(locator, description="Search results")

# Wait for element to disappear (spinners)
self.waits.wait_for_hidden(spinner, description="Loading spinner")

# Wait for URL to change
self.waits.wait_for_url_contains("/search")

# Retry flaky action
self.waits.wait_and_retry(
    action=lambda: locator.click(),
    description="stubborn button",
    retries=3
)

# Custom condition
self.waits.poll_until(
    lambda: self.locate(".cart-count").inner_text() == "3",
    description="cart count equals 3"
)
```

---

## 👨‍💻 Author

Framework designed and maintained by **Anish Kumar** (Automation Lead).  
Architecture mirrors the Java/Selenium/TestNG POM framework — same patterns, Python idioms.

---

## 📜 License

Internal automation use only. All rights reserved.
