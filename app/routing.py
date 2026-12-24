SPECIALIZED_TEAMS = {
    "Billing": "Billing Support",
    "Onboarding": "Customer Onboarding",
    "Integration": "Integrations Support",
    "Data Loss": "Critical Support",
    "Performance": "Performance Support",
}

PRODUCT_TEAMS = {
    "DataBridge Pro": "DataBridge Support",
    "CloudSync": "CloudSync Support",
    "AnalyticsHub": "AnalyticsHub Support",
    "SecureVault": "SecureVault Support",
    "WorkflowEngine": "WorkflowEngine Support",
}

SECURITY_AREAS = {"Authentication", "SSO", "SSO Configuration", "Key Management", "Encryption"}


def route_ticket(product=None, category=None, product_area=None, urgency=None):
    if urgency == "P1" or category == "Data Loss":
        return "Critical Support"
    if category in SPECIALIZED_TEAMS:
        return SPECIALIZED_TEAMS[category]
    if product_area in SECURITY_AREAS:
        return "Security Support"
    return PRODUCT_TEAMS.get(product, "Technical Support")
