"""
Agentic Customer Support Workflow Bot - Admin Dashboard.

Run with:
    streamlit run dashboard/app.py

Configure the backend URL with the API_BASE_URL environment variable
(defaults to http://localhost:8000).

Pages (matching the project spec):
  Home              - system metrics
  Live Chat         - test the bot interactively
  Conversations     - table of all conversations
  Conversation Detail - full chat history, intent, knowledge, tools, escalation
  Tickets           - table of all support tickets
  Ticket Detail      - full ticket info + admin status/notes update
  Knowledge Base     - view policy documents, test retrieval
  Tool Call Logs      - all agent tool activity
  Analytics            - distributions and rates
"""

from collections import Counter
from datetime import datetime

import streamlit as st

from api_client import API_BASE_URL, get, patch, post

st.set_page_config(page_title="Agentic Customer Support Workflow Bot", layout="wide")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

STATUS_BADGES = {
    "message_received": "📨 message received",
    "intent_classified": "🏷️ intent classified",
    "knowledge_retrieved": "📚 knowledge retrieved",
    "tool_decision_made": "🤔 tool decision made",
    "tool_executed": "🔧 tool executed",
    "response_generated": "💬 response generated",
    "escalation_checked": "🔍 escalation checked",
    "resolved": "✅ resolved",
    "ticket_created": "🎫 ticket created",
    "escalated": "🔴 escalated",
    "needs_clarification": "🟡 needs clarification",
}

INTENT_LABELS = {
    "order_status": "📦 Order status",
    "refund_request": "💸 Refund request",
    "return_request": "↩️ Return request",
    "account_issue": "🔐 Account issue",
    "payment_issue": "💳 Payment issue",
    "cancellation": "🚫 Cancellation",
    "complaint": "😠 Complaint",
    "product_question": "❓ Product question",
    "general_faq": "📖 General FAQ",
    "unknown": "❔ Unknown",
}

TICKET_STATUS_OPTIONS = ["open", "in_review", "waiting_for_customer", "resolved", "closed"]

SENDER_ICONS = {"customer": "🧑", "ai": "🤖", "system": "⚙️"}


def fmt_dt(value):
    if not value:
        return "-"
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return value


def show_error(error):
    if error:
        st.error(error)
        return True
    return False


def conversation_label(conv):
    intent_label = INTENT_LABELS.get(conv.get("final_intent") or "", "unclassified")
    flag = " 🔴" if conv.get("escalated") else ""
    return f"#{conv['id']} - {intent_label}{flag}"


def ticket_label(t):
    return f"#{t['id']} {t['ticket_code']} - {t['category']} ({t['priority']})"


# ---------------------------------------------------------------------------
# Page: Home
# ---------------------------------------------------------------------------

def page_home():
    st.title("🤖 Agentic Customer Support Workflow Bot")
    st.caption("AI answers simple cases, uses tools for business data, and escalates risky cases to humans.")

    health, error = get("/health")
    if show_error(error):
        st.info(f"Make sure the backend is running and reachable at **{API_BASE_URL}**.")
        return

    cols = st.columns(4)
    cols[0].metric("Status", health["status"].upper())
    cols[1].metric("Environment", health["env"])
    cols[2].metric("Demo mode", "ON" if health["demo_mode"] else "OFF")
    cols[3].metric("Database", "connected" if health["database_connected"] else "unreachable")

    if health["demo_mode"]:
        st.success(
            "Demo mode is ON - intent classification, RAG retrieval, and tool decisions all use "
            "built-in rule-based mocks, so the full workflow works without any AI API key."
        )

    st.divider()
    st.subheader("System metrics")

    metrics, error = get("/dashboard/metrics")
    if show_error(error):
        return

    cols = st.columns(4)
    cols[0].metric("Total conversations", metrics["total_conversations"])
    cols[1].metric("Resolved by AI", metrics["resolved_by_ai"])
    cols[2].metric("Escalated cases", metrics["escalated_cases"])
    cols[3].metric("Tickets created", metrics["tickets_created"])

    cols = st.columns(4)
    cols[0].metric("Tool calls", metrics["tool_calls"])
    cols[1].metric("Failed tool calls", metrics["failed_tool_calls"])
    cols[2].metric("Avg. confidence", f"{metrics['average_confidence']:.2f}" if metrics.get("average_confidence") is not None else "-")
    cols[3].metric("Top issue type", INTENT_LABELS.get(metrics.get("top_issue_type") or "", "-"))

    st.divider()
    st.subheader("Get started")
    st.markdown(
        "1. Go to **Demo Mode** below (or use the button here) to load sample customers/orders/payments, "
        "the knowledge base, and run 6 demo conversations.\n"
        "2. Try **Live Chat** to test the bot yourself.\n"
        "3. Check **Conversations** and **Tickets** to see what the agent decided.\n"
        "4. Look at **Tool Call Logs** to see exactly which business APIs were called.\n"
        "5. Check **Analytics** for distributions across intents and escalation rate."
    )
    if st.button("📥 Load Demo Data Now", type="primary"):
        with st.spinner("Seeding mock data and running 6 demo conversations..."):
            result, error = post("/demo/seed")
        if not show_error(error):
            st.success(
                f"Seeded {result.get('customers_created', 0)} customers, "
                f"{result.get('orders_created', 0)} orders, {result.get('payments_created', 0)} payments, "
                f"{result.get('documents_created', 0)} knowledge docs, and ran "
                f"{result.get('demo_conversations_created', 0)} demo conversations."
            )


# ---------------------------------------------------------------------------
# Page: Live Chat
# ---------------------------------------------------------------------------

def page_live_chat():
    st.title("💬 Live Chat")
    st.caption("Test the bot interactively - pick a mock customer (optional) and send a message.")

    customers, error = get("/customers")
    customer_options = {"(anonymous)": None}
    if not error and customers:
        for c in customers:
            customer_options[f"{c['customer_code']} - {c['name']} ({c['customer_type']})"] = c["customer_code"]

    if "live_chat_conversation_id" not in st.session_state:
        st.session_state.live_chat_conversation_id = None
    if "live_chat_history" not in st.session_state:
        st.session_state.live_chat_history = []

    selected_customer_label = st.selectbox("Customer", list(customer_options.keys()))
    customer_code = customer_options[selected_customer_label]

    if st.button("🔄 Start new conversation"):
        st.session_state.live_chat_conversation_id = None
        st.session_state.live_chat_history = []
        st.rerun()

    for sender, text in st.session_state.live_chat_history:
        with st.chat_message("user" if sender == "customer" else "assistant"):
            st.write(text)

    message = st.chat_input("Type a customer message...")
    if message:
        st.session_state.live_chat_history.append(("customer", message))
        body = {"text": message, "conversation_id": st.session_state.live_chat_conversation_id}
        if customer_code and st.session_state.live_chat_conversation_id is None:
            body["customer_code"] = customer_code

        result, error = post("/chat/message", json_body=body)
        if show_error(error):
            return

        st.session_state.live_chat_conversation_id = result["conversation"]["id"]
        st.session_state.live_chat_history.append(("ai", result["response_text"]))
        st.rerun()

    if st.session_state.live_chat_history:
        conv_id = st.session_state.live_chat_conversation_id
        st.caption(f"Conversation #{conv_id} - open **Conversation Detail** to see the full trace.")


# ---------------------------------------------------------------------------
# Page: Conversations
# ---------------------------------------------------------------------------

def page_conversations():
    st.title("📋 Conversations")

    col1, col2 = st.columns(2)
    status_filter = col1.selectbox("Filter by status", ["(all)"] + list(STATUS_BADGES.keys()))
    escalated_filter = col2.selectbox("Filter by escalation", ["(all)", "Escalated only", "Not escalated"])

    params = {"limit": 200}
    if status_filter != "(all)":
        params["status"] = status_filter
    if escalated_filter == "Escalated only":
        params["escalated"] = True
    elif escalated_filter == "Not escalated":
        params["escalated"] = False

    conversations, error = get("/conversations", params=params)
    if show_error(error):
        return
    if not conversations:
        st.info("No conversations yet. Go to **Live Chat** or load demo data from **Home**.")
        return

    rows = [
        {
            "ID": c["id"],
            "Customer ID": c.get("customer_id") or "-",
            "Intent": INTENT_LABELS.get(c.get("final_intent") or "", "-"),
            "Status": STATUS_BADGES.get(c["status"], c["status"]),
            "Escalated?": "🔴 Yes" if c["escalated"] else "No",
            "Started": fmt_dt(c["started_at"]),
        }
        for c in conversations
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    st.caption(f"{len(conversations)} conversation(s). Open **Conversation Detail** to inspect one.")


# ---------------------------------------------------------------------------
# Page: Conversation Detail
# ---------------------------------------------------------------------------

def page_conversation_detail():
    st.title("🔍 Conversation Detail")

    conversations, error = get("/conversations", params={"limit": 200})
    if show_error(error):
        return
    if not conversations:
        st.info("No conversations yet.")
        return

    options = {conversation_label(c): c["id"] for c in conversations}
    selected_label = st.selectbox("Select a conversation", list(options.keys()))
    conversation_id = options[selected_label]

    conv, error = get(f"/conversations/{conversation_id}")
    if show_error(error):
        return

    st.markdown(f"### Conversation #{conv['id']}")
    st.caption(
        f"Status: {STATUS_BADGES.get(conv['status'], conv['status'])} | "
        f"Intent: {INTENT_LABELS.get(conv.get('final_intent') or '', '-')} | "
        f"Escalated: {'🔴 Yes' if conv['escalated'] else 'No'} | "
        f"Started: {fmt_dt(conv['started_at'])}"
    )
    if conv.get("linked_ticket_id"):
        st.info(f"Linked ticket: #{conv['linked_ticket_id']} (see **Tickets** page)")

    st.divider()
    st.subheader("Chat history")
    for msg in conv.get("messages", []):
        icon = SENDER_ICONS.get(msg["sender"], "•")
        with st.chat_message("user" if msg["sender"] == "customer" else "assistant"):
            st.write(f"{icon} {msg['text']}")
            if msg["sender"] == "ai" and msg.get("intent"):
                st.caption(f"intent={msg['intent']}, confidence={msg.get('intent_confidence')}, risk={msg.get('risk_level')}")

    st.divider()
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Retrieved knowledge")
        logs, error = get("/audit-logs", params={"conversation_id": conversation_id, "event_type": "KNOWLEDGE_RETRIEVED"})
        if not error and logs:
            for log in logs:
                chunks = (log.get("details") or {}).get("chunks", [])
                for chunk in chunks:
                    st.markdown(f"**[{chunk['document_title']}]** (score={chunk['score']})")
                    st.caption(chunk["chunk_text"])
        else:
            st.caption("No knowledge retrieval recorded for this conversation.")

    with col2:
        st.subheader("Tool calls")
        tool_calls, error = get("/tool-call-logs", params={"conversation_id": conversation_id})
        if not error and tool_calls:
            for tc in tool_calls:
                status_icon = "✅" if tc["status"] == "success" else "❌"
                st.markdown(f"{status_icon} **{tc['tool_name']}**")
                st.json({"input": tc["tool_input"], "output": tc["tool_output"]}, expanded=False)
        else:
            st.caption("No tool calls recorded for this conversation.")

    st.divider()
    st.subheader("Audit history")
    logs, error = get("/audit-logs", params={"conversation_id": conversation_id, "limit": 100})
    if not show_error(error) and logs:
        rows = [
            {"Time": fmt_dt(l["created_at"]), "Event": l["event_type"], "Actor": l["actor"], "Message": l["message"]}
            for l in reversed(logs)
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Page: Tickets
# ---------------------------------------------------------------------------

def page_tickets():
    st.title("🎫 Tickets")

    col1, col2, col3 = st.columns(3)
    status_filter = col1.selectbox("Status", ["(all)"] + TICKET_STATUS_OPTIONS)
    category_filter = col2.selectbox(
        "Category", ["(all)", "refund", "delivery_complaint", "account_issue", "payment_issue", "product_issue"]
    )
    priority_filter = col3.selectbox("Priority", ["(all)", "low", "medium", "high", "urgent"])

    params = {"limit": 200}
    if status_filter != "(all)":
        params["status"] = status_filter
    if category_filter != "(all)":
        params["category"] = category_filter
    if priority_filter != "(all)":
        params["priority"] = priority_filter

    tickets, error = get("/tickets", params=params)
    if show_error(error):
        return
    if not tickets:
        st.info("No tickets yet.")
        return

    rows = [
        {
            "ID": t["id"],
            "Ticket": t["ticket_code"],
            "Category": t["category"],
            "Priority": t["priority"],
            "Status": t["status"],
            "Escalation reason": t.get("escalation_reason") or "-",
            "Created": fmt_dt(t["created_at"]),
        }
        for t in tickets
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)
    st.caption(f"{len(tickets)} ticket(s). Open **Ticket Detail** to review and update one.")


# ---------------------------------------------------------------------------
# Page: Ticket Detail
# ---------------------------------------------------------------------------

def page_ticket_detail():
    st.title("🎫 Ticket Detail")

    tickets, error = get("/tickets", params={"limit": 200})
    if show_error(error):
        return
    if not tickets:
        st.info("No tickets yet.")
        return

    options = {ticket_label(t): t["id"] for t in tickets}
    selected_label = st.selectbox("Select a ticket", list(options.keys()))
    ticket_id = options[selected_label]

    ticket, error = get(f"/tickets/{ticket_id}")
    if show_error(error):
        return

    st.markdown(f"### {ticket['ticket_code']}")
    st.caption(f"Category: {ticket['category']} | Priority: {ticket['priority']} | Created: {fmt_dt(ticket['created_at'])}")

    st.subheader("Customer message")
    st.write(ticket.get("original_message") or ticket["summary"])

    st.subheader("AI analysis")
    st.json(ticket.get("ai_analysis") or {}, expanded=False)

    st.subheader("Tool results")
    st.json(ticket.get("tool_results") or {}, expanded=False)

    if ticket.get("escalation_reason"):
        st.warning(f"Escalation reason: {ticket['escalation_reason']}")

    st.divider()
    st.subheader("Admin review")

    new_status = st.selectbox("Status", TICKET_STATUS_OPTIONS, index=TICKET_STATUS_OPTIONS.index(ticket["status"]))
    new_notes = st.text_area("Admin notes", value=ticket.get("admin_notes") or "")

    if st.button("💾 Save changes", type="primary"):
        result, error = patch(f"/tickets/{ticket_id}", json_body={"status": new_status, "admin_notes": new_notes})
        if not show_error(error):
            st.success("Ticket updated.")
            st.rerun()


# ---------------------------------------------------------------------------
# Page: Knowledge Base
# ---------------------------------------------------------------------------

def page_knowledge_base():
    st.title("📚 Knowledge Base")

    documents, error = get("/knowledge")
    if show_error(error):
        return

    if not documents:
        st.info("Knowledge base is empty.")
        if st.button("📥 Seed knowledge base"):
            result, error = post("/knowledge/seed")
            if not show_error(error):
                st.success(result["message"])
                st.rerun()
        return

    st.caption(f"{len(documents)} policy document(s) loaded.")
    for doc in documents:
        with st.expander(f"📄 {doc['title']} ({doc['category']})"):
            st.text(doc["content"])

    st.divider()
    st.subheader("Test retrieval")
    query = st.text_input("Try a customer question", value="Do you offer refunds?")
    if st.button("🔍 Search"):
        result, error = get("/knowledge/search", params={"query": query, "top_k": 3})
        if not show_error(error):
            if result["missing_info"]:
                st.warning("No relevant policy found above the confidence threshold (missing_info=True).")
            for r in result["results"]:
                st.markdown(f"**[{r['document_title']}]** score={r['score']}")
                st.caption(r["chunk_text"])


# ---------------------------------------------------------------------------
# Page: Tool Call Logs
# ---------------------------------------------------------------------------

def page_tool_call_logs():
    st.title("🔧 Tool Call Logs")

    col1, col2 = st.columns(2)
    tool_options = [
        "(all)", "search_knowledge_base", "get_order_status", "get_customer_profile",
        "get_payment_status", "create_support_ticket", "create_refund_request", "escalate_to_human",
    ]
    tool_filter = col1.selectbox("Tool", tool_options)
    status_filter = col2.selectbox("Status", ["(all)", "success", "failed"])

    params = {"limit": 300}
    if tool_filter != "(all)":
        params["tool_name"] = tool_filter
    if status_filter != "(all)":
        params["status"] = status_filter

    logs, error = get("/tool-call-logs", params=params)
    if show_error(error):
        return
    if not logs:
        st.info("No tool calls recorded yet.")
        return

    rows = [
        {
            "Time": fmt_dt(l["created_at"]),
            "Conversation": f"#{l['conversation_id']}",
            "Tool": l["tool_name"],
            "Status": "✅ success" if l["status"] == "success" else "❌ failed",
            "Input": str(l.get("tool_input") or {})[:60],
            "Error": l.get("error_message") or "-",
        }
        for l in logs
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Page: Analytics
# ---------------------------------------------------------------------------

def page_analytics():
    st.title("📊 Analytics")

    conversations, error = get("/conversations", params={"limit": 500})
    if show_error(error):
        return
    tickets, terror = get("/tickets", params={"limit": 500})
    tool_calls, toerror = get("/tool-call-logs", params={"limit": 1000})

    if not conversations:
        st.info("No data yet - load demo data from **Home** first.")
        return

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Intent distribution")
        intent_counts = Counter(c.get("final_intent") or "unclassified" for c in conversations)
        st.bar_chart({INTENT_LABELS.get(k, k): v for k, v in intent_counts.items()})

    with col2:
        st.subheader("Escalation rate")
        escalated = sum(1 for c in conversations if c["escalated"])
        total = len(conversations)
        rate = (escalated / total * 100) if total else 0
        st.metric("Escalated", f"{escalated} / {total}", f"{rate:.0f}%")

    st.divider()
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Ticket categories")
        if not terror and tickets:
            category_counts = Counter(t["category"] for t in tickets)
            st.bar_chart(category_counts)
        else:
            st.caption("No tickets yet.")

    with col4:
        st.subheader("Tool call outcomes")
        if not toerror and tool_calls:
            status_counts = Counter(tc["status"] for tc in tool_calls)
            st.bar_chart(status_counts)
        else:
            st.caption("No tool calls yet.")

    st.divider()
    st.subheader("AI resolution rate")
    resolved = sum(1 for c in conversations if not c["escalated"])
    st.metric("Resolved by AI without escalation", f"{resolved} / {len(conversations)}")


# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------

PAGES = {
    "Home": page_home,
    "Live Chat": page_live_chat,
    "Conversations": page_conversations,
    "Conversation Detail": page_conversation_detail,
    "Tickets": page_tickets,
    "Ticket Detail": page_ticket_detail,
    "Knowledge Base": page_knowledge_base,
    "Tool Call Logs": page_tool_call_logs,
    "Analytics": page_analytics,
}

st.sidebar.title("Support Bot Admin")
selected_page = st.sidebar.radio("Navigate", list(PAGES.keys()))
st.sidebar.divider()
st.sidebar.caption(f"Backend API:\n`{API_BASE_URL}`")

PAGES[selected_page]()
