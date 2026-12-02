from datetime import date
 
import requests
import streamlit as st
 
st.set_page_config(page_title="Personal Finance Tracker", layout="wide")
st.title("Personal Finance Tracker")
st.caption("Локальный учебный MVP без авторизации")
 
API = st.sidebar.text_input(
    "Адрес FastAPI", value="http://127.0.0.1:8000"
).rstrip("/")
 
 
def api_request(method, path, payload=None):
    try:
        response = requests.request(
            method, f"{API}{path}", json=payload, timeout=10
        )
        response.raise_for_status()
        if response.status_code == 204:
            return {}
        return response.json()
    except requests.RequestException as error:
        st.error(f"Не удалось выполнить запрос: {error}")
        return None
 
 
accounts = api_request("GET", "/api/v1/accounts")
categories = api_request("GET", "/api/v1/categories")
if accounts is None or categories is None:
    st.stop()
 
tab_accounts, tab_categories, tab_transactions, tab_summary = st.tabs(
    ["Счета", "Категории", "Операции", "Сводка"]
)
 
with tab_accounts:
    st.subheader("Мои счета")
    st.dataframe(accounts, use_container_width=True)
    with st.form("new_account"):
        name = st.text_input("Название счёта")
        kind = st.selectbox("Тип счёта", ["card", "cash", "savings", "deposit", "investment"])
        opening_balance = st.text_input("Начальный остаток", "0.00")
        submitted = st.form_submit_button("Добавить счёт")
        if submitted:
            result = api_request("POST", "/api/v1/accounts", {
                "name": name, "kind": kind, "opening_balance": opening_balance
            })
            if result is not None:
                st.rerun()
 
with tab_categories:
    st.subheader("Категории")
    st.dataframe(categories, use_container_width=True)
    with st.form("new_category"):
        name = st.text_input("Название категории")
        kind = st.selectbox("Тип категории", ["income", "expense"])
        submitted = st.form_submit_button("Добавить категорию")
        if submitted:
            result = api_request("POST", "/api/v1/categories", {
                "name": name, "kind": kind
            })
            if result is not None:
                st.rerun()
 
with tab_transactions:
    st.subheader("Финансовые операции")
    transactions = api_request("GET", "/api/v1/transactions")
    if transactions is not None:
        st.dataframe(transactions, use_container_width=True)
    if not accounts:
        st.info("Сначала создай счёт на вкладке 'Счета'.")
    else:
        with st.form("new_transaction"):
            kind = st.selectbox("Тип операции", ["income", "expense", "transfer"])
            account_options = {f"{a['name']} (id={a['id']})": a["id"] for a in accounts}
            options = list(account_options)
            selected_from = st.selectbox("Счёт списания", options)
            selected_to = st.selectbox("Счёт получения", options)
            related_categories = [c for c in categories if c["kind"] == kind]
            category_options = {f"{c['name']} (id={c['id']})": c["id"] for c in related_categories}
            selected_category = st.selectbox(
                "Категория (не используется для перевода)",
                list(category_options) if category_options else ["Нет доступных категорий"],
            )
            amount = st.text_input("Сумма", "100.00")
            operation_date = st.date_input("Дата", value=date.today())
            note = st.text_input("Комментарий (необязательно)")
            submitted = st.form_submit_button("Сохранить операцию")
            if submitted:
                from_id = account_options[selected_from] if kind in ("expense", "transfer") else None
                to_id = account_options[selected_to] if kind in ("income", "transfer") else None
                category_id = category_options.get(selected_category) if kind != "transfer" else None
                payload = {
                    "kind": kind,
                    "from_account_id": from_id,
                    "to_account_id": to_id,
                    "category_id": category_id,
                    "amount": amount,
                    "operation_date": operation_date.isoformat(),
                    "note": note or None,
                }
                result = api_request("POST", "/api/v1/transactions", payload)
                if result is not None:
                    st.rerun()
 
with tab_summary:
    st.subheader("Финансовая сводка")
    summary = api_request("GET", "/api/v1/summary")
    if summary is not None:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Доходы", f"{summary['income']} ₽")
        col2.metric("Расходы", f"{summary['expense']} ₽")
        col3.metric("Чистый поток", f"{summary['net_flow']} ₽")
        col4.metric("Общий остаток", f"{summary['total_balance']} ₽")
