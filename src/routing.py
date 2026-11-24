"""Phase 2: send each ticket to the right team and set a response deadline.

Rules, checked in order:
  1. Category confidence below 50%  -> Triage desk (a human picks the team)
  2. High urgency with a security reason -> Security team
  3. Otherwise the category decides the team (CATEGORY_TEAMS below)

Every High-urgency ticket also raises an alert for the team lead.
"""

CATEGORY_TEAMS = {
    "PAYMENT": "Billing",
    "INVOICE": "Billing",
    "REFUND": "Billing",
    "CANCEL": "Billing",
    "SUBSCRIPTION": "Billing",
    "ORDER": "Orders & Delivery",
    "DELIVERY": "Orders & Delivery",
    "SHIPPING": "Orders & Delivery",
    "ACCOUNT": "Accounts",
    "CONTACT": "Customer Care",
    "FEEDBACK": "Customer Care",
}
TRIAGE_TEAM = "Triage desk"
SECURITY_TEAM = "Security"

# How quickly the team must reply, in hours.
SLA_HOURS = {"High": 1, "Medium": 8, "Low": 24}


def route_ticket(category: str, urgency: str, urgency_reason: str, needs_review: bool) -> dict:
    """Return {'team', 'sla_hours', 'alert', 'route_reason'} for one analysed ticket."""
    if needs_review:
        team, why = TRIAGE_TEAM, "model unsure of category"
    elif urgency == "High" and urgency_reason.startswith("security"):
        team, why = SECURITY_TEAM, "security risk"
    else:
        team = CATEGORY_TEAMS.get(category, TRIAGE_TEAM)
        why = f"category {category}"
    return {
        "team": team,
        "sla_hours": SLA_HOURS[urgency],
        "alert": urgency == "High",
        "route_reason": why,
    }
