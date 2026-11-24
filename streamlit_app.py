"""SupportSense app: Analyze, Dashboard, Tickets and How it works.

Run:  .venv/bin/streamlit run streamlit_app.py
"""
import re
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from src.analyzer import analyze_ticket
from src.storage import clear_tickets, load_tickets, save_tickets

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

st.set_page_config(page_title="SupportSense", page_icon=str(ROOT / "assets" / "logo_icon.svg"),
                   layout="wide")
st.logo(str(ROOT / "assets" / "logo.svg"), size="large")

# Badge colour names, and the matching exact colours for charts and tables.
URGENCY_COLORS = {"High": "red", "Medium": "orange", "Low": "green"}
SENTIMENT_COLORS = {"Negative": "red", "Neutral": "gray", "Positive": "green"}
URGENCY_HEX = {"High": "#e5484d", "Medium": "#f08c00", "Low": "#2f9e69"}
SENTIMENT_HEX = {"Negative": "#e5484d", "Neutral": "#8b8d98", "Positive": "#2f9e69"}
ACCENT = "#6e62e5"

EXAMPLES = {
    "Double charge": "I've been charged twice for my subscription, and nobody has responded to my previous complaint!",
    "Login problem": "I can't log into my account, it keeps saying wrong password",
    "Hacked account": "My account was hacked and someone changed my email",
    "Late delivery": "My package hasn't arrived yet and it has been 10 days",
    "Question": "What payment methods do you accept?",
    "Praise": "Your support team was excellent, thanks for the quick help!",
}


# ---------------- Shared helpers ----------------
@st.cache_data
def load_sample_pool() -> list[str]:
    """Messages used by the 'Add 20 sample tickets' button."""
    manual = pd.read_csv(DATA / "eval" / "manual_samples.csv")["text"].tolist()
    bitext = pd.read_csv(DATA / "processed" / "test.csv")["text"].sample(200, random_state=1).tolist()
    return manual + bitext


def add_sample_tickets() -> None:
    sample = pd.Series(load_sample_pool()).sample(20).tolist()
    save_tickets([analyze_ticket(t) for t in sample])
    st.toast("Added 20 sample tickets", icon=":material/check:")


def plain(text: str) -> str:
    """Show a customer message as plain text inside Markdown (no accidental formatting)."""
    return re.sub(r"([\\`*_{}\[\]<>#$~:|])", r"\\\1", " ".join(str(text).split()))


def hours(n: int) -> str:
    return f"{n} hour" + ("" if n == 1 else "s")


def page_header(title: str, subtitle: str) -> None:
    """Page title on the left, demo-data menu on the right."""
    left, right = st.columns([5, 2], vertical_alignment="center")
    with left:
        st.title(title)
        st.caption(subtitle)
    with right, st.container(horizontal=True, horizontal_alignment="right"):
        with st.popover("Demo data", icon=":material/science:"):
            st.caption("Fill the app with example tickets, or start again from empty.")
            if st.button("Add 20 sample tickets", icon=":material/playlist_add:",
                         width="stretch", key=f"add_{title}"):
                add_sample_tickets()
            if st.button("Clear all tickets", icon=":material/delete:",
                         width="stretch", key=f"clear_{title}"):
                clear_tickets()
                st.session_state.pop("last_result", None)
                st.toast("All tickets cleared", icon=":material/check:")


def empty_state(key: str) -> None:
    with st.container(border=True, horizontal_alignment="center"):
        st.space("medium")
        st.subheader("No tickets yet", icon=":material/inbox:", text_alignment="center")
        st.caption("Analyze a message on the Analyze page, or load example tickets to explore.",
                   text_alignment="center")
        if st.button("Add 20 sample tickets", type="primary", icon=":material/playlist_add:", key=key):
            add_sample_tickets()
            st.rerun()
        st.space("medium")


def ticket_panel(t: dict, heading: str) -> None:
    """The full analysis of one ticket: priority, message, and why it was routed this way."""
    with st.container(border=True):
        st.caption(heading)
        with st.container(horizontal=True):
            st.badge(f"{t['urgency']} urgency", icon=":material/priority_high:",
                     color=URGENCY_COLORS[t["urgency"]])
            st.badge(f"Reply within {hours(int(t['sla_hours']))}", icon=":material/schedule:", color="gray")
            if t["needs_review"]:
                st.badge("Needs review", icon=":material/visibility:", color="orange")
        st.markdown(f"#### {plain(t['text'])}")
        st.progress(float(t["confidence"]), text=f"Category confidence {float(t['confidence']):.0%}")
        st.table(
            {
                ":material/label: Category": f":blue-badge[{t['category']}]",
                ":material/mood: Sentiment":
                    f":{SENTIMENT_COLORS[t['sentiment']]}-badge[{t['sentiment']}] "
                    f"VADER score {float(t['sentiment_score']):+.2f}",
                ":material/bolt: Why this urgency": plain(t["urgency_reason"]),
                ":material/groups: Assigned team": f":violet-badge[{t['team']}] {plain(t['route_reason'])}",
            },
            border="horizontal",
        )
        if t["alert"]:
            st.error(f"Alert sent to the {t['team']} team lead: high-urgency ticket.",
                     icon=":material/notifications_active:")
        if t["needs_review"]:
            st.warning("The model isn't confident about the category. A support agent should check this ticket.",
                       icon=":material/visibility:")


def ticket_table(df: pd.DataFrame, columns: list[str], **kwargs):
    """Tickets as a table with coloured urgency and sentiment badges."""
    display = df.assign(  # one-item lists so the table can show coloured badges
        urgency=df["urgency"].astype(str).map(lambda u: [u]),
        sentiment=df["sentiment"].map(lambda s: [s]),
    )
    return st.dataframe(
        display,
        hide_index=True,
        column_order=columns,
        column_config={
            "ticket_id": st.column_config.NumberColumn("ID", width=60),
            "urgency": st.column_config.MultiselectColumn(
                "Urgency", options=list(URGENCY_HEX), color=list(URGENCY_HEX.values()), width=90),
            "text": st.column_config.TextColumn("Message", width=270),
            "category": st.column_config.TextColumn("Category", width=110),
            "team": st.column_config.TextColumn("Team", width=130),
            "sla_hours": st.column_config.NumberColumn("Reply in", format="%d h", width=75),
            "sentiment": st.column_config.MultiselectColumn(
                "Sentiment", options=list(SENTIMENT_HEX), color=list(SENTIMENT_HEX.values()), width=95),
            "confidence": st.column_config.ProgressColumn(
                "Confidence", min_value=0, max_value=1, format="percent", width=110),
            "needs_review": st.column_config.CheckboxColumn("Review?", width=70),
            "created_at": st.column_config.DatetimeColumn("Received", format="MMM DD, HH:mm", width=120),
        },
        **kwargs,
    )


# ---------------- Charts ----------------
def text_color() -> str:
    return "#ecedf1" if st.context.theme.type == "dark" else "#16181d"


def bar_chart(data: pd.DataFrame, column: str, label: str) -> alt.Chart:
    """Horizontal bars, biggest first, with the count written next to each bar."""
    base = alt.Chart(data).encode(
        y=alt.Y(f"{column}:N", sort="-x", title=None,
                axis=alt.Axis(ticks=False, domain=False, labelLimit=125, minExtent=125, labelPadding=8)),
        x=alt.X("tickets:Q", axis=None, scale=alt.Scale(domain=[0, max(int(data["tickets"].max()), 1) * 1.15])),
        tooltip=[alt.Tooltip(f"{column}:N", title=label), alt.Tooltip("tickets:Q", title="Tickets")],
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height={"band": 0.62}, color=ACCENT)
    labels = base.mark_text(align="left", dx=6, fontWeight=600, color=text_color()).encode(text="tickets:Q")
    return (bars + labels).configure_view(strokeWidth=0)


def stacked_chart(tickets: pd.DataFrame) -> alt.Chart:
    """Tickets per team, split by urgency, busiest team first."""
    data = tickets.assign(urgency=tickets["urgency"].astype(str)).groupby(
        ["team", "urgency"]).size().reset_index(name="tickets")
    data["level"] = data["urgency"].map({u: i for i, u in enumerate(URGENCY_HEX)})
    return alt.Chart(data).mark_bar(height={"band": 0.62}, cornerRadius=2).encode(
        y=alt.Y("team:N", title=None, sort=alt.EncodingSortField("tickets", op="sum", order="descending"),
                axis=alt.Axis(ticks=False, domain=False, labelLimit=125, minExtent=125, labelPadding=8)),
        x=alt.X("tickets:Q", title=None, axis=alt.Axis(tickMinStep=1, domain=False, ticks=False)),
        color=alt.Color("urgency:N", title=None,
                        scale=alt.Scale(domain=list(URGENCY_HEX), range=list(URGENCY_HEX.values())),
                        legend=alt.Legend(orient="top", symbolType="circle", columnPadding=18)),
        order=alt.Order("level:Q"),
        tooltip=[alt.Tooltip("team:N", title="Team"), alt.Tooltip("urgency:N", title="Urgency"),
                 alt.Tooltip("tickets:Q", title="Tickets")],
    ).configure_view(strokeWidth=0)


def donut_chart(tickets: pd.DataFrame, column: str, colors: dict[str, str], label: str) -> alt.Chart:
    """Share of tickets per level, with the total in the middle."""
    data = tickets[column].astype(str).value_counts().reindex(list(colors), fill_value=0)
    data = data.rename_axis(column).reset_index(name="tickets")
    data["share"] = data["tickets"] / max(int(data["tickets"].sum()), 1)
    data["level"] = range(len(data))
    arcs = alt.Chart(data).mark_arc(innerRadius=58, outerRadius=84, cornerRadius=3, padAngle=0.03).encode(
        theta=alt.Theta("tickets:Q", stack=True),
        color=alt.Color(f"{column}:N", title=None,
                        scale=alt.Scale(domain=list(colors), range=list(colors.values())),
                        legend=alt.Legend(orient="bottom", symbolType="circle", columnPadding=18)),
        order=alt.Order("level:Q"),
        tooltip=[alt.Tooltip(f"{column}:N", title=label), alt.Tooltip("tickets:Q", title="Tickets"),
                 alt.Tooltip("share:Q", title="Share", format=".0%")],
    )
    total = alt.Chart(pd.DataFrame({"n": [int(data["tickets"].sum())]})).mark_text(
        fontSize=26, fontWeight=600, color=text_color(), dy=-4).encode(text="n:Q")
    caption = alt.Chart(pd.DataFrame({"t": ["tickets"]})).mark_text(
        fontSize=12, color="#8b8d98", dy=16).encode(text="t:N")
    return (arcs + total + caption).configure_view(strokeWidth=0)


def chart_card(title: str, caption: str, chart: alt.Chart, description: str, height: int = 260) -> None:
    with st.container(border=True, height="stretch"):
        st.subheader(title)
        st.caption(caption)
        st.altair_chart(chart.properties(height=height), alt=description)


# ---------------- Page: Analyze ----------------
def use_example() -> None:
    st.session_state.ticket_text = EXAMPLES[st.session_state.example]
    st.session_state.example = None


def analyze_page() -> None:
    page_header("Analyze a ticket",
                "Paste a customer message to get its category, sentiment, urgency and the team it goes to.")

    left, right = st.columns(2, gap="large")
    with left:
        st.pills("Try an example", list(EXAMPLES), key="example", on_change=use_example, wrap=True)
        with st.form("analyze_form", clear_on_submit=False):
            text = st.text_area(
                "Customer message",
                key="ticket_text",
                height=190,
                placeholder="e.g. I was charged twice for my order and need a refund",
            )
            submitted = st.form_submit_button("Analyze ticket", type="primary", icon=":material/search:")
        if submitted:
            try:
                result = analyze_ticket(text)
            except ValueError as err:
                st.warning(str(err), icon=":material/edit:")
            else:
                save_tickets([result])
                st.session_state.last_result = result

    with right:
        result = st.session_state.get("last_result")
        if result:
            ticket_panel(result, "Latest result")
        else:
            with st.container(border=True, horizontal_alignment="center"):
                st.space("large")
                st.subheader("Your result appears here", icon=":material/analytics:", text_alignment="center")
                st.caption("Pick an example on the left or paste a message, then press Analyze ticket.",
                           text_alignment="center")
                st.space("large")

    tickets = load_tickets()
    if not tickets.empty:
        st.subheader("Recently analyzed")
        recent = tickets.sort_values(["created_at", "ticket_id"], ascending=False).head(5)
        ticket_table(recent, ["ticket_id", "urgency", "text", "category", "team", "sla_hours", "sentiment"],
                     alt="The five most recently analyzed tickets")


# ---------------- Page: Dashboard ----------------
def dashboard_page() -> None:
    page_header("Dashboard", "Workload, priority and customer mood across all analyzed tickets.")
    tickets = load_tickets()
    if tickets.empty:
        empty_state("empty_dashboard")
        return

    total = len(tickets)
    high = int((tickets["urgency"] == "High").sum())
    negative = int((tickets["sentiment"] == "Negative").sum())
    review = int(tickets["needs_review"].sum())
    alerts = int(tickets["alert"].sum())

    def share(n: int) -> str:
        return f"{n / total:.0%} of tickets"

    off = {"delta_color": "off", "delta_arrow": "off"}
    kpis = st.columns(5)
    kpis[0].metric("Total tickets", total, "all analyzed", **off, border=True, height="stretch",
                   icon=":material/confirmation_number:")
    kpis[1].metric("High priority", high, share(high), **off, border=True, height="stretch",
                   icon=":material/priority_high:")
    kpis[2].metric("Negative sentiment", negative, share(negative), **off, border=True, height="stretch",
                   icon=":material/sentiment_dissatisfied:")
    kpis[3].metric("Needs review", review, share(review), **off, border=True, height="stretch",
                   icon=":material/visibility:",
                   help="Category confidence below 50%, so a person should check the ticket.")
    kpis[4].metric("Open alerts", alerts, share(alerts), **off, border=True, height="stretch",
                   icon=":material/notifications_active:",
                   help="Every High-urgency ticket alerts the team lead.")

    team_col, urg_col, sent_col = st.columns([5, 3, 3])
    with team_col:
        chart_card("Workload by team", "Tickets per team, split by urgency.", stacked_chart(tickets),
                   "Number of tickets sent to each team, split by urgency level")
    with urg_col:
        chart_card("Urgency", "How quickly tickets need a reply.",
                   donut_chart(tickets, "urgency", URGENCY_HEX, "Urgency"),
                   "Share of tickets per urgency level")
    with sent_col:
        chart_card("Sentiment", "How customers feel.",
                   donut_chart(tickets, "sentiment", SENTIMENT_HEX, "Sentiment"),
                   "Share of tickets per sentiment")

    cat_col, attention_col = st.columns([4, 7])
    with cat_col:
        counts = tickets["category"].value_counts().rename_axis("category").reset_index(name="tickets")
        chart_card("Categories", "What customers are writing about.",
                   bar_chart(counts, "category", "Category"),
                   "Number of tickets in each category", height=max(200, 30 * len(counts)))
    with attention_col, st.container(border=True, height="stretch"):
        st.subheader("Needs attention first")
        st.caption("High-urgency tickets, newest first. These have a 1-hour reply deadline.")
        urgent = tickets[tickets["urgency"] == "High"].head(8)
        if urgent.empty:
            st.success("No high-urgency tickets right now.", icon=":material/check_circle:")
        else:
            ticket_table(urgent, ["ticket_id", "text", "team", "sentiment", "created_at"],
                         alt="High-urgency tickets that need a reply first")


# ---------------- Page: Tickets ----------------
def tickets_page() -> None:
    page_header("Tickets", "Every analyzed ticket, high urgency first. Select a row to see why it was routed that way.")
    tickets = load_tickets()
    if tickets.empty:
        empty_state("empty_tickets")
        return

    with st.container(border=True):
        f_search, f_cat, f_team = st.columns([4, 3, 3])
        search = f_search.text_input("Search", placeholder="Search message text, e.g. refund",
                                     icon=":material/search:")
        cat_filter = f_cat.multiselect("Category", sorted(tickets["category"].unique()), placeholder="All categories")
        team_filter = f_team.multiselect("Team", sorted(tickets["team"].unique()), placeholder="All teams")
        with st.container(horizontal=True, gap="large", vertical_alignment="bottom"):
            urg_filter = st.pills("Urgency", list(URGENCY_HEX), selection_mode="multi")
            sent_filter = st.pills("Sentiment", list(SENTIMENT_HEX), selection_mode="multi")
            review_only = st.toggle("Needs manual review only")

    view = tickets
    if urg_filter:
        view = view[view["urgency"].isin(urg_filter)]
    if sent_filter:
        view = view[view["sentiment"].isin(sent_filter)]
    if cat_filter:
        view = view[view["category"].isin(cat_filter)]
    if team_filter:
        view = view[view["team"].isin(team_filter)]
    if search:
        view = view[view["text"].str.contains(search, case=False, regex=False)]
    if review_only:
        view = view[view["needs_review"]]

    table_col, detail_col = st.columns([2, 1], gap="medium")
    with table_col:
        st.markdown(f"**{len(view)}** of {len(tickets)} tickets")
        event = ticket_table(
            view,
            ["ticket_id", "urgency", "text", "category", "team", "sla_hours", "sentiment"],
            height=520, key="ticket_table", on_select="rerun", selection_mode="single-row",
            alt="Analyzed support tickets sorted by urgency",
        )
        st.download_button("Download these tickets as CSV", view.to_csv(index=False),
                           file_name="supportsense_tickets.csv", icon=":material/download:")
    with detail_col:
        rows = [r for r in event.selection.rows if r < len(view)]
        if rows:
            ticket = view.iloc[rows[0]].to_dict()
            ticket["urgency"] = str(ticket["urgency"])
            ticket_panel(ticket, f"Ticket #{ticket['ticket_id']} · received {ticket['created_at']:%b %d, %H:%M}")
        else:
            with st.container(border=True, horizontal_alignment="center"):
                st.space("large")
                st.subheader("Select a ticket", icon=":material/touch_app:", text_alignment="center")
                st.caption("Click the box at the start of a row to see the full analysis and routing reason.",
                           text_alignment="center")
                st.space("large")


# ---------------- Page: How it works ----------------
def about_page() -> None:
    st.title("How it works")
    st.caption("Four steps run on every message. Each one gives a reason a support agent can check.")

    steps = [
        (":material/label:", "1. Category", "TF-IDF + Logistic Regression",
         "A trained model sorts the message into one of 11 topics, such as REFUND or ACCOUNT."),
        (":material/mood:", "2. Sentiment", "VADER (pre-trained)",
         "Scores the tone from −1 to +1 and labels it Negative, Neutral or Positive."),
        (":material/bolt:", "3. Urgency", "Keyword rules + sentiment",
         "Money, security, legal or urgent wording means High. Something broken means Medium."),
        (":material/alt_route:", "4. Routing", "Team + reply deadline",
         "Picks the team and a reply deadline: 1 hour for High, 8 for Medium, 24 for Low."),
    ]
    for col, (icon, title, method, description) in zip(st.columns(4), steps):
        with col, st.container(border=True, height="stretch"):
            st.subheader(title, icon=icon)
            st.badge(method, color="violet")
            st.write(description)

    with st.container(horizontal=True):
        st.metric("Category accuracy", "99.6%", border=True, icon=":material/target:",
                  help="On 4,756 held-out test tickets (reports/metrics.txt).")
        st.metric("Macro F1", "0.997", border=True, icon=":material/balance:")
        st.metric("Review threshold", "50%", border=True, icon=":material/visibility:",
                  help="Tickets below this category confidence go to the Triage desk for a manual check.")
        st.metric("Storage", "SQLite", border=True, icon=":material/database:")

    arch_tab, matrix_tab = st.tabs(["Architecture", "Confusion matrix"])
    with arch_tab:
        st.image(str(ROOT / "reports" / "architecture.png"), width="stretch",
                 alt="SupportSense architecture diagram")
    with matrix_tab:
        st.image(str(ROOT / "reports" / "confusion_matrix.png"), width=720,
                 alt="Confusion matrix of the category model on the test set")


# ---------------- Navigation ----------------
page = st.navigation(
    [
        st.Page(analyze_page, title="Analyze", icon=":material/search:", url_path="analyze", default=True),
        st.Page(dashboard_page, title="Dashboard", icon=":material/dashboard:", url_path="dashboard"),
        st.Page(tickets_page, title="Tickets", icon=":material/list_alt:", url_path="tickets"),
        st.Page(about_page, title="How it works", icon=":material/info:", url_path="how-it-works"),
    ],
    position="top",
)
page.run()
