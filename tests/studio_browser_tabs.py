"""Exercise the same tab by its visible tab or the responsive overflow."""
from playwright.sync_api import expect


def select_studio_tab(page, label):
    tab = page.get_by_role("tab", name=label, exact=True)
    overflow = page.get_by_role("button", name="More tabs", exact=True)
    expect(tab.or_(overflow).first).to_be_visible(timeout=30000)
    if tab.is_visible():
        tab.click()
    else:
        overflow.click()
        page.get_by_role("button", name=label, exact=True).click()
    expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
