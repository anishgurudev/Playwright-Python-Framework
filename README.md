# 🎭 Playwright Python E-Commerce Automation Framework

A robust, scalable, **Page Object Model** framework built with **Playwright + Python + pytest**.  
Mirrors the architecture of the Java/Selenium/TestNG framework — same structure, Python idioms.

---

## 📁 Project Structure

```
playwright-python-framework/
│
├── base/
│   └── base_page.py          # Parent for all Page Objects (actions, waits, js, navigate)
│
├── config/
│   ├── config.properties     # Browser, URL, timeouts, headless (like config.properties)
│   └── config_reader.py      # Typed getters for config values (like ConfigReader.java)
│
├── locators/                 # ⭐ Selectors ONLY — separated from page logic
│   ├── home_page_locators.py
│   └── search_page_locators.py
│
├── pages/                    # Page Object classes — UI actions per page
│   ├── home_page.py
│   └── search_page.py
│
├── tests/                    # Test classes — assertions only
│   ├── test_home_page.py
│   └── test_search_page.py
│
├── utils/
│   ├── action_utils.py       # click, fill, hover, get_text (like SeleniumAction.java)
│   ├── wait_utils.py         # Smart waits + retry (like WaitUtils.java)
│   ├── js_utils.py           # JavaScript interactions (like JavaScriptUtils.java)
│   ├── screenshot_utils.py   # Screenshot capture (like ScreenshotUtil.java)
│   └── logger.py             # Loguru logging (like Log4j2)
│
├── reports/html/             # Auto-generated HTML reports (timestamped per run)
├── screenshots/              # Failure screenshots
├── logs/                     # Timestamped log files
│
├── conftest.py               # Fixtures + hooks + dynamic report naming
├── pytest.ini                # pytest config + marker registration
└── requirements.txt          # All dependencies
```

---

## 🔧 Technology Stack

| Layer           | Tool                  | Java Equivalent         |
|-----------------|-----------------------|-------------------------|
| Language        | Python 3.10+          | Java                    |
| Test Runner     | pytest                | TestNG                  |
| Automation      | Playwright            | Selenium WebDriver      |
| Design Pattern  | Page Object Model     | Page Object Model       |
| Reporting       | pytest-html           | ExtentReports           |
| Logging         | loguru                | Log4j2                  |
| Config          | config.properties     | config.properties       |

---

## ⚙️ Setup

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Install Playwright browsers (Chromium, Firefox, WebKit)
playwright install

# 3. Configure
# Edit config/config.properties
```

---

## 🚀 Running Tests

```bash
# Run ALL tests
pytest

# Run SMOKE tests only
pytest -m smoke

# Run with visible browser (debug mode)
pytest --headed

# Run specific test file
pytest tests/test_home_page.py

# Run specific test by name
pytest -k "test_logo_is_visible"

# Run with specific browser
pytest --browser-name=firefox

# View HTML report (auto-opens timestamped report)
open reports/html/test_report_Production_chromium_*.html
```

---

## 🛡️ Anti-Flakiness Strategy (3 Layers)

| Layer | What | Where |
|-------|------|--------|
| 1 | Playwright auto-wait (visible + stable + enabled) | Built-in to every action |
| 2 | Smart explicit waits (spinners, network, URL) | `WaitUtils` |
| 3 | Retry wrapper for transient failures | `WaitUtils.wait_and_retry()` |

---

## 📊 Reports

Each test run generates a **unique timestamped HTML report**:
```
reports/html/test_report_Production_chromium_2024-06-15_14-30-00.html
```

Reports include:
- ✅ Pass/fail per test with duration
- 📸 Screenshot on failure (auto-attached)
- 🌍 Environment table (browser, URL, run time)

---

## 👨‍💻 Author
Framework designed by Anish Kumar (Automation Lead).  
Python + Playwright edition mirroring the Java/Selenium/TestNG POM architecture.
