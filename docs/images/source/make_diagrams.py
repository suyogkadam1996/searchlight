"""Draws the README diagrams as SVG and PNG (diagrams as code).

Run:  python docs/images/source/make_diagrams.py
Edit the boxes and arrows below to change a diagram.
"""
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from svgkit import *  # noqa: E402,F403

BROWN = "#7a6a3a"

# ======================= 1. PROCESS FLOW (swimlanes) =======================
s = SVG(2200, 760)
s.lane(20, 20, 2160, 170, "Customer", "#fbfdfc", GREEN)
s.lane(20, 190, 2160, 380, "Searchlight", BLUE_BG, BLUE)
s.lane(20, 570, 2160, 170, "Online shop", "#fbfdfc", BROWN)

s.pill(170, 105, 170, 46, "Opens the shop")
s.box(400, 105, 200, 76, ["Types a search", "suggestions appear", "at every letter"])
s.box(1690, 105, 190, 76, ["Sees the products", "and the filters", "with numbers"])
s.diamond(1900, 105, 150, 110, ["Is it the", "right one?"])
s.pill(2090, 105, 150, 46, "“This one!”")

s.diamond(400, 380, 180, 120, ["Article", "number?"])
s.box(650, 380, 200, 84, ["Correct typing mistakes", "“ligth” → “light”, and", "say what was changed"], stroke=BLUE)
s.box(895, 380, 190, 84, ["Apply the filters", "only gray, only metal:", "before choosing"], stroke=BLUE)
s.box(1170, 285, 230, 84, ["Search by words", "same letters: names,", "brands, numbers · best 100"], stroke=BLUE)
s.box(1170, 475, 230, 84, ["Search by meaning", "similar ideas: “pouffe” = “pouf”", "small AI · best 100"], stroke=BLUE)
s.box(1435, 380, 190, 84, ["Make one list", "a product on both", "lists moves up"], stroke=BLUE)
s.box(1690, 380, 190, 84, ["Count for the filters", "gray 152, black 24,", "4 stars 108 ..."], stroke=BLUE)
s.box(2010, 380, 200, 84, ["Remember the search", "corrected? unknown words?", "chosen?"], stroke=BLUE)

s.box(1690, 655, 220, 84, ["Looks at searches", "without a choice", "compares words and meaning"])
s.box(1390, 655, 220, 84, ["Improves something", "better product texts,", "another setting"])
s.diamond(1100, 655, 190, 126, ["Better in the", "exam?"])
s.pill(800, 655, 220, 46, "New search goes live")

s.arrow([(255, 105), (298, 105)])
s.arrow([(400, 143), (400, 318)])
s.arrow([(490, 380), (548, 380)], label="no", label_at=(518, 362))
s.arrow([(400, 440), (400, 540), (1562, 540), (1562, 130), (1593, 130)], label="yes: exactly this product", label_at=(760, 540))
s.arrow([(750, 380), (798, 380)])
s.arrow([(990, 380), (1022, 380), (1022, 285), (1053, 285)])
s.arrow([(990, 380), (1022, 380), (1022, 475), (1053, 475)])
s.arrow([(1285, 285), (1312, 285), (1312, 365), (1338, 365)])
s.arrow([(1285, 475), (1312, 475), (1312, 395), (1338, 395)])
s.arrow([(1530, 380), (1593, 380)])
s.arrow([(1690, 338), (1690, 145)])
s.arrow([(1785, 105), (1823, 105)])
s.arrow([(1975, 105), (2013, 105)], label="yes", label_at=(1995, 87))
s.arrow([(1900, 160), (1900, 222), (480, 222), (480, 145)], label="no: other words, or a filter", label_at=(1180, 222))
s.arrow([(2090, 128), (2090, 336)])
s.arrow([(2010, 422), (2010, 655), (1803, 655)])
s.arrow([(1580, 655), (1503, 655)])
s.arrow([(1280, 655), (1198, 655)])
s.arrow([(1005, 655), (913, 655)], label="yes", label_at=(958, 637))
s.arrow([(1100, 718), (1100, 729), (1390, 729), (1390, 700)], label="no", label_at=(1245, 729))
(HERE / "process-flow.svg").write_text(s.render())

# ======================= 2. ARCHITECTURE =======================
a = SVG(1640, 730)
for x, label in [(110, "People"), (340, "Interfaces"), (760, "Core"), (1180, "AI models"), (1480, "Data")]:
    a.add(f'<text x="{x}" y="34" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="700" '
          f'letter-spacing="1.5" fill="{MUTED}">{label.upper()}</text>')

a.box(110, 150, 150, 52, ["Clara", "customer"], fill=GREEN_BG, stroke=GREEN, r=26)
a.box(110, 250, 150, 52, ["Lena", "online shop"], fill=GREEN_BG, stroke=GREEN, r=26)
a.box(110, 380, 150, 52, ["Other programs", "app, chat ..."], fill=GREEN_BG, stroke=GREEN, r=26)
a.box(110, 500, 150, 52, ["Developer"], fill=GREEN_BG, stroke=GREEN, r=26)
a.box(340, 200, 180, 90, ["Web app", "Streamlit · sign-in", "shop and quality pages"])
a.box(340, 380, 180, 64, ["API", "FastAPI · read only"])
a.box(340, 500, 180, 64, ["Command line", "search, measure, try"])

a.group(520, 60, 480, 430, "One search", "#f7faff", BLUE)
a.box(760, 130, 440, 60, ["Shop (shop.py)", "article number first · then the steps below"], stroke=BLUE)
a.box(645, 230, 210, 70, ["Typing mistakes", "the dictionary is", "the catalogue itself"], stroke=BLUE)
a.box(875, 230, 210, 70, ["Filters", "before the best", "are chosen"], stroke=BLUE)
a.box(645, 335, 210, 70, ["By words", "BM25, built by hand", "each word has points"], stroke=BLUE)
a.box(875, 335, 210, 70, ["By meaning", "compares with all", "42,994 products"], stroke=BLUE)
a.box(760, 440, 440, 60, ["One list out of two", "only the places count (reciprocal rank fusion)"], stroke=BLUE)

a.group(520, 520, 480, 170, "Quality", "#fbfaf4", BROWN)
a.box(645, 620, 210, 90, ["Practice exam", "240 searches,", "as often as we like"], stroke=BROWN)
a.box(875, 620, 210, 90, ["Final exam", "240 secret searches,", "once"], stroke=BROWN)

a.group(1075, 260, 210, 300, "On the same computer", "#fbfaf4", GOLD)
a.box(1180, 345, 180, 84, ["BGE small", "text → 384 numbers", "67 MB, runs offline"], stroke=GOLD)
a.box(1180, 475, 180, 96, ["Second look", "tested and rejected:", "slower, no sure gain"], stroke=GOLD, dash="5 4")

a.group(1375, 60, 220, 500, "PostgreSQL", "#fafafa", INK)
a.box(1485, 135, 190, 60, ["Products", "42,994, from WANDS"], stroke=INK)
a.box(1485, 225, 190, 74, ["Word index", "word → products", "and points"], stroke=INK)
a.box(1485, 335, 190, 74, ["Meanings", "384 numbers each", "pgvector"], stroke=INK)
a.box(1485, 430, 190, 60, ["Filters, spellings", "suggestions while typing"], stroke=INK)
a.box(1485, 515, 190, 50, ["Searches typed", "deleted after a day"], stroke=INK)
a.box(1485, 640, 220, 84, ["Marks by people", "480 searches,", "231,873 judged products"], fill="#fafafa", stroke=LINE)

a.arrow([(185, 150), (215, 150), (215, 185), (248, 185)])
a.arrow([(185, 250), (215, 250), (215, 215), (248, 215)])
a.arrow([(185, 380), (248, 380)])
a.arrow([(185, 500), (248, 500)])
a.arrow([(430, 200), (470, 200), (470, 120), (538, 120)])
a.arrow([(430, 380), (485, 380), (485, 142), (538, 142)])
a.arrow([(430, 515), (470, 515), (470, 620), (518, 620)])
a.arrow([(760, 518), (760, 492)], label="measures", label_at=(825, 505))
a.arrow([(645, 160), (645, 193)])
a.arrow([(875, 160), (875, 193)])
a.arrow([(645, 265), (645, 298)])
a.arrow([(875, 265), (875, 298)])
a.arrow([(645, 370), (645, 408)])
a.arrow([(875, 370), (875, 408)])
a.arrow([(992, 345), (1088, 345)], both=True)
a.arrow([(1000, 475), (1088, 475)], dashed=True)
a.arrow([(1010, 200), (1373, 200)], both=True, label="index, meanings, filters", label_at=(1180, 200))
a.arrow([(1373, 640), (1002, 640)], label="the answer key", label_at=(1190, 640))
(HERE / "architecture.svg").write_text(a.render())

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get("BROWSER_PATH"))
    for name, drawing in (("process-flow", s), ("architecture", a)):
        page = browser.new_page(viewport={"width": drawing.w, "height": drawing.h}, device_scale_factor=1.5)
        page.goto((HERE / f"{name}.svg").as_uri())
        page.screenshot(path=HERE.parent / f"{name}.png")
    browser.close()
print("written")
