import streamlit as st
import pandas as pd
from datetime import date
import matplotlib.pyplot as plt
from database import *
from login import *

st.set_page_config(
    page_title="Personal Finance Manager",
    page_icon="💰",
    layout="wide"
)

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False


if not st.session_state.logged_in:

    menu = st.sidebar.selectbox(
        "Menu",
        ["Login", "Signup"]
    )

    username = st.text_input("Username")
    password = st.text_input(
        "Password",
        type="password"
    )

    if menu == "Signup":

        if st.button("Create Account"):

            if signup(username, password):
                st.success("Account Created")
            else:
                st.error("Username already exists")

    else:

        if st.button("Login"):

            user = login(username, password)

            if user:
                st.session_state.logged_in = True
                st.session_state.user_id = user[0]
                st.rerun()

            else:
                st.error("Invalid Login")

    st.stop()

st.title("💰 Personal Finance Manager")

query = """
SELECT id, date, type, category, amount
FROM transactions
WHERE user_id = ?
ORDER BY date DESC
"""


cursor.execute(
    "SELECT username FROM users WHERE id=?",
    (st.session_state.user_id,)
)

username = cursor.fetchone()[0]

df = pd.read_sql_query(
    query,
    conn,
    params=(st.session_state.user_id,)
)

df.columns = [
    "ID",
    "Date",
    "Type",
    "Category",
    "Amount"
]

if not df.empty:
    df["Date"] = pd.to_datetime(df["Date"], format="mixed")
    df["Month"] = df["Date"].dt.strftime("%Y-%m")
    df["Year"] = df["Date"].dt.year


st.sidebar.header("Add Transaction")

transaction_type = st.sidebar.selectbox(
    "Transaction Type",
    ["Income", "Expense"]
)
if transaction_type == "Expense":
    category = st.sidebar.text_input(
        "category"
    )
else:
    category = transaction_type

amount = st.sidebar.number_input(
    "Amount (₹)",
    min_value=0,
    step=100
)
    
transaction_date = st.sidebar.date_input(
    "Transaction Date",
    value=date.today() 
)

if st.sidebar.button("Add Transaction"):

    if category and amount > 0:

        cursor.execute("""
        INSERT INTO transactions
        (user_id,date,type,category,amount)
        VALUES(?,?,?,?,?)
        """,
        (
            st.session_state.user_id,
            str(transaction_date),
            transaction_type,
            category,
            amount
        ))

        conn.commit()

        st.sidebar.success("Transaction Added!")
        st.rerun()

st.sidebar.divider()

st.sidebar.title("👤 Profile")

st.sidebar.write(f"**Username:** {username}")

if st.sidebar.button("🚪 Logout"):
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.rerun()


income = df[df["Type"] == "Income"]["Amount"].sum()
expense = df[df["Type"] == "Expense"]["Amount"].sum()
savings = income - expense

expense_df = df[df["Type"] == "Expense"]

col1, col2 = st.columns(2)

with col1:

    st.container(border=True).metric("Total Income", f"₹{income:,.2f}")

    st.container(border=True).metric("Total Expense", f"₹{expense:,.2f}")


    st.container(border=True).metric("Savings", f"₹{savings:,.2f}")

with col2:
    st.subheader("Income vs Expense vs Saving")
    values = [income, expense, max(savings, 0)]
    labels = ["Income", "Expense", "Savings"]
    colors = ["#175FD2", "#FF0000", "#009E00FF"]

    fig, ax = plt.subplots(figsize=(4, 4))

    ax.pie(
    values,
    labels=labels,
    colors=colors,
    autopct="%1.1f%%",
    startangle=90,
    wedgeprops={
        "width": 0.65,     
        "edgecolor": "white",
        "linewidth": 2
    },
    textprops={"fontsize": 10}
)

    ax.axis("equal")

    st.pyplot(fig)

st.divider()

st.subheader("🤖 AI Finance Assistant")

question = st.text_input("Ask me about your finances")

if question:

    q = question.lower()

    if "income" or "salary" or "wage" in q:
        st.success(f"💰 Total Income: ₹{income:,.2f}")

    elif "expense" or "spending" or "expenditure" in q:
        st.success(f"💸 Total Expense: ₹{expense:,.2f}")

    elif "saving" or "savings" or "save" in q:
        st.success(f"🏦 Savings: ₹{savings:,.2f}")

    elif "recent transaction" or "latest transaction" or "most recent transaction" in q:

        if not df.empty:
            recent = df.sort_values("Date", ascending=False).head(1)
            st.write("### 🕒 Recent Transactions")
            st.dataframe(
            recent[["Date", "Type", "Category", "Amount"]],
            use_container_width=True)
        else:
            st.info("No transactions found.")

    elif "highest expense" or "most expensive" or "largest expense" or "maximum expense" in q:

        if not expense_df.empty:

            highest = expense_df.groupby("Category")["Amount"].sum()

            st.success(
                f"Highest spending category is {highest.idxmax()} (₹{highest.max():,.2f})"
            )

    elif "highest income" in q:

        income_df = df[df["Type"]=="Income"]

        if not income_df.empty:

            row = income_df.loc[income_df["Amount"].idxmax()]

            st.success(
                f"Highest income ₹{row['Amount']:,.2f}"
            )

    elif "largest transaction" in q:

        row = df.loc[df["Amount"].idxmax()]

        st.success(
            f"Largest transaction was ₹{row['Amount']:,.2f}"
        )

    elif "food" in q:

        food = expense_df[
            expense_df["Category"].str.lower()=="food"
        ]["Amount"].sum()

        st.success(f"Food Expense ₹{food:,.2f}")

    elif "shopping" in q:

        shop = expense_df[
            expense_df["Category"].str.lower()=="shopping"
        ]["Amount"].sum()

        st.success(f"Shopping Expense ₹{shop:,.2f}")

    elif "average expense" in q:

        st.success(
            f"Average Expense ₹{expense_df['Amount'].mean():,.2f}"
        )

    elif "transactions" or "transaction" in q:

        st.success(f"Total Transactions: {len(df)}")

    elif "advice" in q:

        if savings < 0:
            st.error("⚠️ You are spending more than you earn.")

        elif savings < income*0.2:
            st.warning("💡 Try saving at least 20% of your income.")

        else:
            st.success("🎉 Excellent! Your savings are healthy.")

    else:
        st.info("🤖 Sorry! I don't understand that question.")

st.divider()

st.subheader("📋 Transaction History")
st.dataframe(df[["Date", "Type", "Category", "Amount"]], use_container_width=True)

st.divider()

st.subheader("🗑 Delete Transaction")

if not df.empty:

    options = {
        f"{row['Date'].strftime('%Y-%m-%d')} | {row['Type']} | {row['Category']} | ₹{row['Amount']}": row["ID"]
        for _, row in df.iterrows()
    }

    selected = st.selectbox(
        "Select Transaction",
        list(options.keys())
    )

    if st.button("Delete Transaction"):

        cursor.execute(
            """
            DELETE FROM transactions
            WHERE id=? AND user_id=?
            """,
            (
                options[selected],
                st.session_state.user_id
            )
        )

        conn.commit()

        st.success("✅ Transaction Deleted!")

        st.rerun()
else:
    st.info("No transactions to delete.")

st.divider()

st.subheader("📊 Expense Analysis")

expense_df = df[df["Type"] == "Expense"]

if not expense_df.empty:
    chart_data = expense_df.groupby("Category")["Amount"].sum()
    st.bar_chart(chart_data)
else:
    st.info("No expenses added yet.")

st.divider()

col1, col2 = st.columns(2)

with col1:
    st.subheader("📅 Monthly Summary") 
    if not df.empty: 
        monthly_summary = ( 
            df.groupby(["Month", "Type"])["Amount"] .sum() .unstack(fill_value=0) ) 
        st.dataframe( monthly_summary, use_container_width=True)
    else: 
        st.info("No monthly data available.")

with col2:
    st.subheader("📆 Yearly Summary") 
    if not df.empty:
        yearly_summary = (
            df.groupby(["Year", "Type"])["Amount"] .sum() .unstack(fill_value=0) ) 
        st.dataframe( yearly_summary, use_container_width=True )  
    else: 
        st.info("No yearly data available.")
 
st.divider() 

st.subheader("🔍 Filter by Month") 

if not df.empty: 
    months = sorted( df["Month"].unique() ) 
    selected_month = st.selectbox( "Select Month", months ) 
    month_data = df[ df["Month"] == selected_month ] 
    st.dataframe( month_data, use_container_width=True,
    height = 250 )

st.divider()

st.subheader("🎯 Savings Goal")

goal = st.number_input(
    "Enter Savings Goal (₹)",
    min_value=100
)

progress = min(savings / goal, 1.0)

st.progress(progress)

st.write(
    f"Progress: {progress*100:.1f}% "
    f"(₹{savings:,.0f} / ₹{goal:,.0f})"
)

st.divider()

budget = st.number_input(
    "Monthly Expense Budget (₹)",
    max_value=income,
    value=income
)
if expense > budget:
    st.error("⚠️ Budget Exceeded!")
else:
    st.success("✅ Budget Under Control")

st.divider()


