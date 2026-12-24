import sys
from pathlib import Path

# Ensure project root is in sys.path when launched via `streamlit run app/streamlit_app.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import httpx
import streamlit as st

from app.account_health import get_recent_account_tickets
from app.config import API_BASE_URL, LLM_API_KEY, LLM_MODEL
from app.data import load_accounts, load_tickets
from app.schemas import AccountHealthResult, TriageResult

st.set_page_config(
    page_title="DeskMind | AI Support & TAM Portal",
    page_icon=str(PROJECT_ROOT / "assets" / "deskmind-icon.png"),
    layout="wide",
)


def _api_health(base_url: str) -> bool:
    try:
        resp = httpx.get(f"{base_url.rstrip('/')}/health", timeout=3.0)
        return resp.status_code == 200
    except httpx.HTTPError:
        return False


def main():
    st.title("🛡️ DeskMind — AI Support & TAM Portal")
    st.caption("Automated Ticket Triage, Knowledge-Base Grounding & Executive Account Health Intelligence")

    try:
        tickets = load_tickets()
        accounts = load_accounts()
    except Exception as e:
        st.error(f"Error loading datasets: {e}")
        return

    st.sidebar.header("⚙️ Configuration")
    api_url = st.sidebar.text_input("API Base URL", value=API_BASE_URL)
    api_online = _api_health(api_url)
    has_api_key = bool(LLM_API_KEY)
    st.sidebar.info(
        f"**API Status**: {'Online' if api_online else 'Offline'}\n\n"
        f"**Model**: `{LLM_MODEL}`\n\n"
        f"**LLM API Key**: {'Configured' if has_api_key else 'Missing (.env)'}"
    )

    use_demo = st.sidebar.checkbox(
        "Use Offline Demo Mode (Mock LLM)",
        value=not has_api_key,
        help="Sends demo=true to the DeskMind API for deterministic mock inference.",
    )

    if use_demo:
        st.sidebar.warning("⚠️ Running in Offline Demo Mode. API mock inference enabled.")

    tab1, tab2 = st.tabs(["🎫 Ticket Triage", "📊 Account Health Brief"])

    with tab1:
        st.subheader("Intelligent Ticket Triage & SLA Routing")
        st.write(
            "Submit a customer support ticket to classify category, urgency, known issue grounding, "
            "and recommended responder team."
        )

        sample_options = {
            "Custom Ticket": ("", ""),
            "Sample 1: Webhook Failure (CloudSync)": (
                "Webhook from CloudSync not reaching Snowflake",
                "Our CloudSync webhooks are not being delivered to Snowflake. We've verified the endpoint is "
                "reachable and the secret is correctly configured. Last successful delivery: last week. "
                "Failed deliveries since: 9175.",
            ),
            "Sample 2: SSO Authentication Error (WorkflowEngine)": (
                "SSO configuration not working for new users — WorkflowEngine",
                "We set up SSO for WorkflowEngine last month and it works for existing users, but new joiners "
                "can't authenticate. Error: INVALID_CONFIGURATION: missing required field 'endpoint'. "
                "IDP: Azure AD. Plan: Professional.",
            ),
            "Sample 3: Feature Request (DataBridge Pro)": (
                "Request: bulk archive entries in DataBridge Pro Data Ingestion",
                "Currently DataBridge Pro only allows individual archive entries in the Data Ingestion module. "
                "As our usage has scaled to 116 users we urgently need bulk operations. "
                "Workaround is manual one-by-one.",
            ),
        }

        selected_sample = st.selectbox("Load Sample Ticket", list(sample_options.keys()))
        default_subject, default_body = sample_options[selected_sample]

        subject_input = st.text_input(
            "Ticket Subject", value=default_subject, placeholder="e.g. Webhook delivery failure..."
        )
        body_input = st.text_area(
            "Ticket Body", value=default_body, height=140, placeholder="e.g. Describe the customer issue..."
        )

        if st.button("🚀 Analyze Ticket", type="primary"):
            if not subject_input.strip() or not body_input.strip():
                st.error("Please provide both a ticket subject and body before analyzing.")
            else:
                with st.spinner("Calling DeskMind API for triage..."):
                    try:
                        resp = httpx.post(
                            f"{api_url.rstrip('/')}/triage",
                            params={"demo": use_demo},
                            json={"subject": subject_input.strip(), "body": body_input.strip()},
                            timeout=60.0,
                        )
                        resp.raise_for_status()
                        result = TriageResult.model_validate(resp.json())

                        st.success("Triage Analysis Complete")

                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("Product", result.product)
                        m2.metric("Category", result.category)
                        m3.metric("Urgency", result.urgency)
                        m4.metric("Responder Team", result.recommended_team)

                        st.markdown(f"**Product Area**: `{result.product_area}`")

                        if result.known_issue and result.knowledge_base.matched:
                            st.info(
                                f"🔍 **Known Issue Detected**\n\n"
                                f"- **KB Document**: `{result.knowledge_base.path}`\n"
                                f"- **Section**: `{result.knowledge_base.section}`\n"
                                f"- **Similarity Score**: `{result.knowledge_base.score:.4f}`"
                            )
                        else:
                            st.info(
                                "ℹ️ **No Known Issue**: Ticket does not match existing troubleshooting documentation "
                                "above similarity threshold."
                            )

                        with st.expander("🧠 Triage Reasoning", expanded=True):
                            st.write(result.reasoning)

                        st.subheader("✉️ Draft First Response")
                        st.text_area("First Response Message", value=result.first_response, height=120, disabled=True)

                    except httpx.HTTPError as e:
                        st.error(f"⚠️ API request failed: {e}")
                    except Exception as e:
                        st.error(f"⚠️ Error during triage analysis: {e}")

    with tab2:
        st.subheader("Technical Account Management (TAM) Account Health Brief")
        st.write(
            "Select a customer account to generate an executive health summary, risk analysis, and QBR talking points."
        )

        account_labels = [
            f"{a['account_id']} — {a['company']} (Status: {a.get('health_status')}, ARR: ${a.get('arr_usd', 0):,})"
            for a in accounts
        ]
        selected_idx = st.selectbox("Select Account", range(len(accounts)), format_func=lambda i: account_labels[i])
        selected_account = accounts[selected_idx]
        account_id = selected_account["account_id"]

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Health Status", selected_account.get("health_status", "N/A"))
        c2.metric("Usage Trend", selected_account.get("usage_trend", "N/A"))
        c3.metric(
            "Active Seats", f"{selected_account.get('seats_active', 0)} / {selected_account.get('seats_licensed', 0)}"
        )
        c4.metric("Open Tickets", selected_account.get("open_tickets", 0))
        c5.metric("Renewal Date", selected_account.get("renewal_date", "N/A"))

        if st.button("📋 Generate Account Brief", type="primary"):
            with st.spinner("Calling DeskMind API for account health brief..."):
                try:
                    resp = httpx.get(
                        f"{api_url.rstrip('/')}/account-health/{account_id}",
                        params={"demo": use_demo},
                        timeout=60.0,
                    )
                    resp.raise_for_status()
                    brief = AccountHealthResult.model_validate(resp.json())

                    st.success("Executive Health Brief Generated")

                    st.markdown("### 📝 Executive Summary")
                    st.info(brief.executive_summary)

                    recent_history = get_recent_account_tickets(account_id, tickets)
                    if not recent_history:
                        st.warning(
                            "ℹ️ **No Recent Ticket History**: No support tickets were filed for this account within "
                            "the 90-day window (anchored to 2026-05-22). Signals and risks are derived exclusively "
                            "from account-level telemetry."
                        )

                    st.markdown("### ⚠️ Identified Account Risks")
                    if not brief.risks:
                        st.write("No critical open risks identified for this account.")
                    else:
                        for idx, risk in enumerate(brief.risks, 1):
                            sev_color = (
                                "red"
                                if risk.severity == "Critical"
                                else "orange"
                                if risk.severity == "High"
                                else "blue"
                            )
                            with st.container():
                                st.markdown(
                                    f"**{idx}. [{risk.risk_type} Risk - :{sev_color}[{risk.severity}]]** "
                                    f"{risk.explanation}"
                                )
                                if risk.ticket_id and risk.evidence_quote:
                                    st.caption(f'📌 *Ticket Evidence (`{risk.ticket_id}`)*: "{risk.evidence_quote}"')

                    st.markdown("### 🎯 Recommended TAM Talking Points")
                    if not brief.talking_points:
                        st.write("No specific talking points generated.")
                    else:
                        for pt in brief.talking_points:
                            st.markdown(f"- {pt}")

                except httpx.HTTPError as e:
                    st.error(f"⚠️ API request failed: {e}")
                except Exception as e:
                    st.error(f"⚠️ Error generating account brief: {e}")


if __name__ == "__main__":
    main()
