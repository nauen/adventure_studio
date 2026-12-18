"""Exercise the same tab by its visible tab or the responsive overflow."""
from playwright.sync_api import TimeoutError, expect


def select_studio_tab(page, label):
    tab = page.get_by_role("tab", name=label, exact=True)
    overflow = page.get_by_role("button", name="More tabs", exact=True)
    expect(tab.or_(overflow).first).to_be_visible(timeout=30000)
    if tab.is_visible() and tab.get_attribute("aria-selected", timeout=2500) == "true":
        return
    if tab.is_visible():
        try:
            tab.click(timeout=6500)
            expect(tab).to_have_attribute("aria-selected", "true", timeout=12000)
            return
        except TimeoutError:
            pass
    previous = page.viewport_size
    resized = not overflow.is_visible() and previous is not None and previous["width"] > 430
    if resized:
        page.set_viewport_size({"width": 430, "height": previous["height"]})
    try:
        overflow.click(timeout=15000)
        page.get_by_role("button", name=label, exact=True).click(timeout=15000)
        expect(tab).to_have_attribute("aria-selected", "true", timeout=30000)
    finally:
        if resized:
            page.set_viewport_size(previous)
