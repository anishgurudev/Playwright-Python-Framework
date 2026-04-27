# ============================================================
# locators/__init__.py
#
# PURPOSE: Makes 'locators' a Python package.
#
# PHILOSOPHY (Why Locators Are Separate):
#   In POM, we separate WHAT (locators) from HOW (page actions).
#
#   ┌─────────────────────────────────────────────────────────┐
#   │  locators/  ← WHERE the elements are (CSS selectors)    │
#   │  pages/     ← HOW to interact with those elements        │
#   │  tests/     ← WHAT to verify (assertions)               │
#   └─────────────────────────────────────────────────────────┘
#
#   When a developer changes a button's ID:
#     ✓ Update ONE locator file
#     ✗ Don't hunt through 20 test files
# ============================================================
