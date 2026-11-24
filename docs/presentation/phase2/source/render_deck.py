from playwright.sync_api import sync_playwright
import pathlib
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width":1920,"height":1080})
    pg.goto("file://" + str(pathlib.Path("deck.html").resolve())); pg.wait_for_timeout(1000)
    pg.pdf(path="SupportSense_Phase2_Presentation.pdf", width="1920px", height="1080px", print_background=True)
    for i, s in enumerate(pg.locator("section").all(), 1):
        s.screenshot(path=f"d{i:02d}.png")
    b.close()
