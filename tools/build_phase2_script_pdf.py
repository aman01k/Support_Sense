"""Build the Phase 2 presentation script PDF: setup, demo steps, what to say, Q&A.

Run (from SupportSense/):  .venv/bin/python tools/build_phase2_script_pdf.py
Output: docs/presentation/phase2/SupportSense_Phase2_Script.pdf
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

OUT = Path(__file__).resolve().parent.parent / "docs" / "presentation" / "phase2" / "SupportSense_Phase2_Script.pdf"

# Arial on macOS; Liberation Sans (same metrics) on Linux
MAC, LIN = "/System/Library/Fonts/Supplemental/", "/usr/share/fonts/truetype/liberation/"
if Path(MAC + "Arial.ttf").exists():
    files = [MAC + "Arial.ttf", MAC + "Arial Bold.ttf", MAC + "Arial Italic.ttf", MAC + "Courier New.ttf"]
else:
    files = [LIN + "LiberationSans-Regular.ttf", LIN + "LiberationSans-Bold.ttf",
             LIN + "LiberationSans-Italic.ttf", LIN + "LiberationMono-Regular.ttf"]
for name, f in zip(["Arial", "Arial-Bold", "Arial-Italic", "Mono"], files):
    pdfmetrics.registerFont(TTFont(name, f))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic",
                              boldItalic="Arial-Bold")

NAVY, BLUE, ORANGE = colors.HexColor("#13203A"), colors.HexColor("#2350C8"), colors.HexColor("#B24E14")
GREY, LIGHT, PALE = colors.HexColor("#4A5568"), colors.HexColor("#EEF1F7"), colors.HexColor("#F6F7F3")

S = {
    "title": ParagraphStyle("title", fontName="Arial-Bold", fontSize=30, leading=36, textColor=NAVY, alignment=TA_CENTER),
    "subtitle": ParagraphStyle("subtitle", fontName="Arial", fontSize=14, leading=20, textColor=BLUE, alignment=TA_CENTER),
    "center": ParagraphStyle("center", fontName="Arial", fontSize=11, leading=16, textColor=NAVY, alignment=TA_CENTER),
    "part": ParagraphStyle("part", fontName="Arial-Bold", fontSize=18, leading=24, textColor=NAVY, spaceAfter=4),
    "partinfo": ParagraphStyle("partinfo", fontName="Arial", fontSize=10, leading=14, textColor=GREY, spaceAfter=10),
    "slidehead": ParagraphStyle("slidehead", fontName="Arial-Bold", fontSize=12, leading=15, textColor=colors.white),
    "slidemeta": ParagraphStyle("slidemeta", fontName="Arial", fontSize=10, leading=15, textColor=colors.HexColor("#D4DEFF"), alignment=2),
    "label": ParagraphStyle("label", fontName="Arial-Bold", fontSize=8, leading=11, textColor=BLUE),
    "screen": ParagraphStyle("screen", fontName="Arial-Italic", fontSize=9.5, leading=13, textColor=GREY),
    "say": ParagraphStyle("say", fontName="Arial", fontSize=11.5, leading=16.5, textColor=NAVY),
    "body": ParagraphStyle("body", fontName="Arial", fontSize=10.5, leading=15, textColor=NAVY, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Arial-Bold", fontSize=13, leading=18, textColor=BLUE, spaceBefore=10, spaceAfter=6),
    "cell": ParagraphStyle("cell", fontName="Arial", fontSize=9, leading=12, textColor=NAVY),
    "cellb": ParagraphStyle("cellb", fontName="Arial-Bold", fontSize=9, leading=12, textColor=colors.white),
    "mono": ParagraphStyle("mono", fontName="Mono", fontSize=8.5, leading=12, textColor=NAVY),
}

PAGE_W = A4[0] - 4 * cm


def slide_block(n, title, speaker, time, screen, say):
    """One slide: a navy header bar, what's on screen, and what to say."""
    head = Table([[Paragraph(f"Slide {n} · {title}", S["slidehead"]),
                   Paragraph(f"{speaker} · {time}", S["slidemeta"])]],
                 colWidths=[PAGE_W * 0.72, PAGE_W * 0.28])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY),
                              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                              ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    body = [Paragraph("ON SCREEN", S["label"]), Paragraph(screen, S["screen"]), Spacer(1, 6),
            Paragraph("SAY", S["label"])]
    body += [Paragraph(p, S["say"]) for p in say]
    box = Table([[body]], colWidths=[PAGE_W])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALE),
                             ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                             ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    return KeepTogether([head, box, Spacer(1, 12)])


def table(rows, widths, mono_cols=()):
    """A simple table with a navy header row. rows[0] is the header."""
    data = [[Paragraph(c, S["cellb"]) for c in rows[0]]]
    for r in rows[1:]:
        data.append([Paragraph(c, S["mono"] if i in mono_cols else S["cell"]) for i, c in enumerate(r)])
    t = Table(data, colWidths=[PAGE_W * w for w in widths], repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9CFD9")),
             ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    style += [("BACKGROUND", (0, i), (-1, i), LIGHT) for i in range(2, len(data), 2)]
    t.setStyle(TableStyle(style))
    return t


def part(title, info):
    return [CondPageBreak(8 * cm), Paragraph(title, S["part"]), Paragraph(info, S["partinfo"])]


# ---------------------------------------------------------------- content
story = []

story += [Spacer(1, 3.5 * cm), Paragraph("SupportSense · Phase 2", S["title"]), Spacer(1, 6),
          Paragraph("Final Evaluation Script", S["subtitle"]), Spacer(1, 1.0 * cm),
          Paragraph("How to run the project, the demo steps, what to say on each slide, and likely questions", S["center"]),
          Spacer(1, 1.2 * cm),
          Paragraph("<b>Aman</b> · 230065 &nbsp;&nbsp;&nbsp; <b>Shashwat</b> · 230127", S["center"]),
          Paragraph("Natural Language Processing", S["center"]), Spacer(1, 1.5 * cm)]
story.append(table([
    ["Part", "Slides", "Speaker", "Time"],
    ["1. Title, recap and the plan", "1–3", "Aman", "2.5 min"],
    ["2. What we built: pipeline, rules", "4–6", "Aman → Shashwat", "3 min"],
    ["3. What we built: database, routing, dashboard", "7–9", "Aman", "3 min"],
    ["4. Real tickets and the urgency model", "10–11", "Shashwat", "2.5 min"],
    ["5. Live demo", "12 + app", "Aman", "3 min"],
    ["6. What’s left and conclusion", "13–14", "Shashwat", "2 min"],
    ["<b>Total</b>", "", "", "<b>≈ 16 min</b>"],
], [0.47, 0.15, 0.23, 0.15]))
story += [Spacer(1, 12), Paragraph(
    "<b>The one-line story:</b> last time we had a demo on clean data. This time we made it a real system "
    "(rules fixed, database, team routing), tested it honestly on real tickets, and trained an urgency model "
    "that beats our rules.", S["body"]),
    Paragraph("<b>How to use this:</b> learn the main points of each slide and say them in your own words. "
              "Don’t read it out.", S["body"]), PageBreak()]

# ---------------- Setup
story += part("Before the evaluation · How to run the project",
              "Do this the night before and again 10 minutes before you present. Everything runs offline.")
story.append(Paragraph("1. Get the Phase 2 code onto the laptop", S["h2"]))
story.append(Paragraph("Unzip <b>Support_Sense_Phase2.zip</b> (or <font name='Mono'>git pull</font> if it is on GitHub). "
                       "Open a terminal <b>inside the Support_Sense folder</b>.", S["body"]))
story.append(Paragraph("2. First time only: install", S["h2"]))
story.append(table([
    ["Mac / Linux", "Windows"],
    ["python3 -m venv .venv", "python -m venv .venv"],
    [".venv/bin/pip install -r requirements.txt", ".venv\\Scripts\\pip install -r requirements.txt"],
], [0.5, 0.5], mono_cols=(0, 1)))
story.append(Paragraph("3. Start the dashboard", S["h2"]))
story.append(table([
    ["Mac / Linux", "Windows"],
    [".venv/bin/streamlit run streamlit_app.py", ".venv\\Scripts\\streamlit run streamlit_app.py"],
], [0.5, 0.5], mono_cols=(0, 1)))
story.append(Paragraph("It opens in the browser at <font name='Mono'>http://localhost:8501</font>. Leave this terminal running.", S["body"]))
story.append(Paragraph("4. Prepare the dashboard", S["h2"]))
story.append(Paragraph("In the sidebar click <b>Clear all tickets</b>, then <b>Add 20 sample tickets</b>, so the dashboard "
                       "and team chart already have data when you reach it.", S["body"]))
story.append(Paragraph("5. Open a second terminal in the same folder", S["h2"]))
story.append(Paragraph("For the live scripts in demo step 6. Test them once beforehand:", S["body"]))
story.append(table([
    ["What", "Command (Windows: .venv\\Scripts\\python)", "Time"],
    ["Urgency model vs rules", ".venv/bin/python notebooks/08_urgency_classifier.py", "10 s"],
    ["Real-ticket check", ".venv/bin/python notebooks/07_real_data_check.py", "3 s"],
    ["Phase 1 tests still pass", ".venv/bin/python notebooks/04_sentiment_urgency.py", "5 s"],
    ["Edge cases, 0 crashes", ".venv/bin/python notebooks/05_final_tests.py", "3 s"],
], [0.27, 0.6, 0.13], mono_cols=(1,)))
story.append(Paragraph("Checklist", S["h2"]))
story.append(table([
    ["", "Check"],
    ["•", "Slides PDF open in full screen, app open in another browser tab"],
    ["•", "Browser zoom about 125% so the examiners can read the app"],
    ["•", "Laptop charging; notifications off"],
    ["•", "If the app breaks: use the screenshots on slide 9 and keep talking"],
], [0.06, 0.94]))
story.append(PageBreak())

# ---------------- Demo
story += part("The live demo · slide 12", "Aman drives the laptop. About 3 minutes. Practise it twice.")
story.append(table([
    ["#", "Do this", "You will see", "Say"],
    ["1", "Click <b>Hacked account</b> → <b>Analyze ticket</b>",
     "Account 90% · High (security: hacked) · <b>Sent to Security</b> · <b>Reply within 1 hour</b> · red alert box",
     "New in Phase 2: it’s sent to the Security team, must be answered in an hour, and the team lead gets an alert."],
    ["2", "Clear the box, type <i>I was not charged twice, I just want to check my invoice</i> → Analyze",
     "Invoice 92% · <b>Low</b> · Billing · 24 hours",
     "In Phase 1 this was High because of “charged twice”. Now negation is handled, so it’s Low."],
    ["3", "Click <b>Double charge</b> → Analyze",
     "Feedback 27% · yellow “Needs manual review” · High · <b>Triage desk</b> · 1 hour · alert",
     "The model isn’t sure of the category, so a human at the Triage desk picks the team. It’s still urgent, so there’s an alert."],
    ["4", "Scroll to <b>Ticket dashboard</b>",
     "KPI <b>Open alerts</b> · chart <b>Tickets by team</b>",
     "The team lead sees open alerts and how much work each team has."],
    ["5", "In <b>All tickets</b>, pick <b>Team → Security</b>",
     "Only Security tickets, High first, with a Team and Reply-within column",
     "Each team can see just its own queue. Everything is now saved in a SQLite database."],
    ["6", "Switch to the terminal: run <font name='Mono'>notebooks/08_urgency_classifier.py</font>",
     "Always Medium 41% · Rules 34% · Trained 63% · High recall 66%",
     "This is the trained urgency model on real tickets, live. It beats our rules by almost 30 points."],
], [0.04, 0.27, 0.32, 0.37]))
story += [Spacer(1, 8), Paragraph(
    "<b>Avoid:</b> the <i>Late delivery</i> example still gets the wrong category (it’s flagged for review). "
    "If it comes up, say: “Wrong category, but low confidence, so it goes to the Triage desk.”", S["body"]),
    PageBreak()]

# ---------------- Slides
story += part("Part 1 · Title, recap and the plan", "Goal: remind them what Phase 1 was, then show the plan and what we finished.")
story += [
    slide_block(1, "Title", "Aman", "15 s", "Navy title slide, orange “Phase 2” tag.", [
        "Good morning. I am Aman, 230065, and this is Shashwat, 230127.",
        "Last time we presented SupportSense. Today we show <b>Phase 2</b>: what we built since then, "
        "and how it does on <b>real</b> tickets."]),
    slide_block(2, "Where Phase 1 ended", "Aman", "45 s", "One message in, three answers out; three numbers at the bottom.", [
        "Quick recap. SupportSense reads a support message and gives three answers: the <b>category</b> from TF-IDF and "
        "Logistic Regression, the <b>sentiment</b> from VADER, and the <b>urgency</b> from keyword rules.",
        "We got 99.6% category accuracy and 100% urgency on our own test messages.",
        "<b>But</b> all of that was on clean, template-made data. We had never tested it on real tickets. "
        "That was our biggest limitation."]),
    slide_block(3, "What we promised, and what we did", "Aman", "60 s", "Three cards: Data, Models, System, each step marked Done, Partly or Next.", [
        "At the end of Phase 1 we listed nine next steps. Here is where each one stands.",
        "<b>Done</b>: the urgency classifier, negation in the rules, a database, and routing tickets to the right team.",
        "<b>Partly</b>: we couldn’t get real company tickets, so we used <b>3,000 real public tickets</b> instead, "
        "and their priority labels stand in for agent priorities.",
        "<b>Next</b>: DistilBERT, several categories per ticket, and connecting an email inbox.",
        "We also added one thing that wasn’t on the list: testing honestly on real tickets."]),
]
story += part("Part 2 · What we built: pipeline and rules", "Goal: show the new parts of the system and the rule fixes.")
story += [
    slide_block(4, "What changed in the pipeline", "Aman", "45 s", "Pipeline diagram; new boxes in orange.", [
        "This is the system now. The orange boxes are new.",
        "The urgency rules are smarter. After them, a new <b>routing</b> step picks the team, a reply deadline and whether to alert. "
        "Tickets are stored in <b>SQLite</b>, and the dashboard has new charts and filters.",
        "At the bottom: the <b>trained urgency model</b>. It’s tested on real tickets, but not in the app yet. We’ll explain why.",
        "Shashwat will start with the rules."]),
    slide_block(5, "Negation: “not” now counts", "Shashwat", "50 s", "The rule on the left; four examples with Before and Now.", [
        "In Phase 1 our biggest rule mistake was negation. “I was <b>not</b> charged twice” was marked High.",
        "The fix is simple: before we accept a keyword, we look at the <b>3 words before it</b>. "
        "If one is a negation word like “not”, “never” or “didn’t”, we ignore the keyword.",
        "So that message is now Low. But “I was charged twice” is still High. And in “I <b>don’t know why</b> I was charged twice”, "
        "the “don’t” is too far away, so it correctly stays High."]),
    slide_block(6, "Two more fixes, and nothing broke", "Shashwat", "45 s", "Two new rules; table of three Phase 1 edge cases now fixed.", [
        "Two more fixes. If the customer says the problem is <b>resolved</b>, it’s now Low. "
        "And common typos of “can’t”, like “cnat”, now count as a problem.",
        "These were three of the failures we showed you last time. All three are fixed.",
        "Most importantly, nothing broke: still 100% urgency on our 36 test messages, and 0 crashes in 18 edge cases. "
        "Sarcasm is still wrong, because that comes from VADER."]),
]
story += part("Part 3 · Database, routing, dashboard", "Goal: show the system side of Phase 2.")
story += [
    slide_block(7, "From a CSV file to SQLite", "Aman", "40 s", "CSV vs SQLite cards; the table’s columns; why not PostgreSQL.", [
        "We replaced the CSV file with a <b>SQLite database</b>. A CSV can break if two agents save at the same time. "
        "SQLite is a real SQL database in one file, it is safe for that, and it’s built into Python, so no server is needed.",
        "The orange columns are new: the team, the reply deadline, the alert and the reason for the route.",
        "Old tickets from the CSV are moved in automatically. And because we use plain SQL, moving to PostgreSQL later is easy."]),
    slide_block(8, "Every ticket gets a team and a deadline", "Aman", "50 s", "Three routing rules in order; team table; deadlines 1 h, 8 h, 24 h.", [
        "Routing works like our urgency rules: three rules, checked in order.",
        "One: if the model is unsure, under 50%, the ticket goes to a <b>Triage desk</b>, where a person picks the team. "
        "Two: High urgency for a security reason goes to the <b>Security</b> team. Three: otherwise the category decides, "
        "using this table. Refund or Payment goes to Billing, Order or Delivery to Orders and Delivery, and so on.",
        "Each ticket also gets a deadline: <b>1 hour</b> for High, with an alert to the team lead, 8 hours for Medium, 24 for Low."]),
    slide_block(9, "What the support team sees now", "Aman", "30 s", "Dashboard screenshot and one result card.", [
        "In the dashboard, every result now shows the team, the deadline and the alert. "
        "There’s a new tickets-by-team chart, an open-alerts count, and a team filter. I’ll show this live in a minute.",
        "Now Shashwat will show the most important part: real tickets."]),
]
story += part("Part 4 · Real tickets and the urgency model", "Goal: be honest about the drop, then show the improvement.")
story += [
    slide_block(10, "How it does on real tickets", "Shashwat", "60 s", "Navy card “3,000”; bars Bitext vs Real; two boxes at the bottom.", [
        "We couldn’t get company tickets, so we tested on <b>3,000 real English support emails</b> from the Tobi-Bueck dataset. "
        "They are much longer: about 60 words, not 9.",
        "As we expected, the score drops a lot. Average confidence goes from <b>91% to 40%</b>, and <b>78%</b> of tickets are "
        "sent for manual review, compared with 1.6% before.",
        "For real billing tickets, only 16% reach Billing and 69% go to the Triage desk.",
        "But this is the safety check working. When the model doesn’t know, a <b>human decides</b>, instead of the ticket "
        "silently going to the wrong team. Only 16% went to a wrong team."]),
    slide_block(11, "A trained urgency model beats our rules", "Shashwat", "60 s", "Bars for three methods; how it was trained; top words.", [
        "Our urgency rules also dropped on real tickets, to 34%. That’s worse than always guessing “Medium”, which gets 41%.",
        "So we did the next step from our plan: <b>learn</b> urgency instead of writing rules. Same recipe as the category model: "
        "TF-IDF and Logistic Regression, trained on 19,000 real tickets with priority labels, with the same clean split.",
        "On the same 4,750 test tickets it gets <b>63%</b>, and it catches <b>66%</b> of urgent tickets instead of 26%.",
        "It learned sensible words: critical, urgent, severe, crash. The labels are noisy, so 63% is a fair result.",
        "It’s not in the app yet, because it was trained on a different company’s tickets than the category model."]),
]
story += part("Part 5 · Live demo", "Follow the demo table on page 3.")
story += [slide_block(12, "Let’s see Phase 2 running", "Aman", "3 min", "Demo slide for a moment, then switch to the browser.", [
    "Now let’s see it running. Follow steps 1 to 6 in the demo table.",
    "When done: “That’s the full Phase 2 system. Shashwat will finish with what’s left.”"])]
story += part("Part 6 · What’s left and conclusion", "Goal: show we know the limits, and end on one clear sentence.")
story += [
    slide_block(13, "What it still can’t do", "Shashwat", "45 s", "Six cards; next steps at the bottom.", [
        "What’s left. The biggest one is still <b>company data</b>: the category model is trained on Bitext, and real tickets "
        "show it needs real training data.",
        "The urgency model is offline until we have priorities from the same company. VADER still misses sarcasm. "
        "Tickets still get one category, English only, and there’s no email inbox yet.",
        "Next: retrain on real data, try DistilBERT if TF-IDF stays weak, allow several categories, and connect email."]),
    slide_block(14, "Conclusion", "Shashwat", "30 s", "Blue slide; three numbers; thank you.", [
        "To sum up: Phase 2 turned our demo into a system that <b>routes tickets</b>, and showed <b>honestly</b> how it does on real data.",
        "Four of nine next steps done and two more partly; urgency on real tickets went from 34% to 63%; and nothing broke.",
        "Thank you. We’re happy to take your questions."]),
    PageBreak()]

# ---------------- Q&A
story += part("Likely questions", "Short answers. Open the file only if they ask to see code.")
qa = [
    ["Last time you rejected Tobi-Bueck. Why use it now?",
     "We rejected it for <b>training the category model</b>: half German, messy labels. Now we use only the English part, "
     "and only to <b>test</b> on real text and as a stand-in for agent priorities. We say clearly that its labels are noisy."],
    ["Why is the urgency model not in the app?",
     "It learned from an IT company’s tickets, while our categories come from Bitext e-commerce messages. Mixing them would be "
     "confusing. It’s saved in models/urgency_model.joblib, ready once we have priorities from the same company."],
    ["Why is 63% good when Bitext gave 99.6%?",
     "Different task, real messy text, noisy labels (a data breach labelled medium). Guessing the most common label gives 41%, "
     "our rules 34%. 63% is a big step up."],
    ["Why did your rules do so badly on real tickets?",
     "They were written for short Bitext messages. Real tickets are long, formal emails and use words like “critical” or "
     "“outage” that weren’t in our keyword lists. That’s exactly why learning urgency is better."],
    ["How does negation handling work?",
     "src/urgency.py, _is_negated(): it looks at the 3 words before a keyword. If one is a negation word, the keyword is ignored."],
    ["Why 3 words?",
     "It catches “was not charged” and “haven’t been charged” but not a far-away “don’t” like “I don’t know why I was charged twice”."],
    ["Why SQLite and not PostgreSQL?",
     "Built into Python, no server, one file, enough for one team. The code is plain SQL, so moving later is easy."],
    ["How does routing decide the team?",
     "src/routing.py: unsure → Triage desk; High + security → Security; otherwise a category-to-team table. "
     "Deadlines: High 1 h + alert, Medium 8 h, Low 24 h."],
    ["Why not try DistilBERT now?",
     "It needs a GPU and its real benefit is on messy real data with good labels, which we don’t have yet. It’s our next step."],
    ["Is 78% flagged for review a failure?",
     "It shows the model is out of its depth on real tickets, which we expected. The safety check correctly sends them to a "
     "human instead of the wrong team."],
]
story.append(table([["Question", "Answer"]] + qa, [0.3, 0.7]))
story.append(Paragraph("Code to show", S["h2"]))
story.append(table([
    ["If they ask…", "Open", "Show"],
    ["Negation", "src/urgency.py", "NEGATION_WORDS, _is_negated()"],
    ["Resolved / typo rules", "src/urgency.py", "RESOLVED_PHRASES, MEDIUM_KEYWORDS (last line)"],
    ["Routing", "src/routing.py", "CATEGORY_TEAMS, SLA_HOURS, route_ticket()"],
    ["Database", "src/storage.py", "SCHEMA, save_tickets(), load_tickets()"],
    ["Whole system", "src/analyzer.py", "analyze_ticket() now also calls route_ticket()"],
    ["Real-ticket test", "notebooks/07_real_data_check.py", "run it live (3 s)"],
    ["Urgency model", "notebooks/08_urgency_classifier.py", "Pipeline + model.fit; run it live (10 s)"],
    ["Saved results", "reports/real_data_check.txt, reports/urgency_classifier.txt", "the printed numbers"],
], [0.22, 0.43, 0.35], mono_cols=(1,)))
story.append(Paragraph("Numbers to remember", S["h2"]))
story.append(table([
    ["What", "Number"],
    ["Plan progress", "4 of 9 done, 2 partly, 3 next"],
    ["Phase 1 tests after the changes", "Urgency still 100% on 36 · 0 crashes in 18"],
    ["Real tickets tested", "3,000 English (Tobi-Bueck), about 60 words each"],
    ["Category confidence", "91% Bitext → 40% real"],
    ["Sent for manual review", "1.6% Bitext → 78% real"],
    ["Real billing tickets", "16% to Billing · 69% Triage · 16% wrong team"],
    ["Urgency on 4,750 real test tickets", "Always Medium 41% · rules 34% · trained 63%"],
    ["Urgent tickets caught (High recall)", "rules 26% → trained 66%"],
    ["Urgency model training data", "19,000 train / 4,750 test (stratified, seed 42)"],
    ["Deadlines", "High 1 h + alert · Medium 8 h · Low 24 h"],
], [0.45, 0.55]))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Arial", 8)
    canvas.setFillColor(GREY)
    if doc.page > 1:
        canvas.drawString(2 * cm, 1.2 * cm, "SupportSense · Phase 2 Script")
        canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                        topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                        title="SupportSense Phase 2 Script", author="Aman, Shashwat")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("Saved", OUT)
