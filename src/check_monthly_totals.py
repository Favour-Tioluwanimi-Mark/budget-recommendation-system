import pandas as pd

df = pd.read_csv("data/Daily Household Transactions.csv")
df["Date"] = pd.to_datetime(df["Date"], format="mixed", dayfirst=True)

excluded = [
    "Investment", "Recurring Deposit",
    "Public Provident Fund", "Money transfer"
]

spending = df[
    (df["Income/Expense"] == "Expense") &
    (~df["Category"].isin(excluded))
].copy()

spending["Month"] = spending["Date"].dt.to_period("M")

recalculated = spending.groupby("Month")["Amount"].sum()

saved = pd.read_csv("results/monthly_spending.csv")
saved["Month"] = pd.to_datetime(saved["Month"]).dt.to_period("M")
saved = saved.set_index("Month")["Amount"]

comparison = pd.DataFrame({
    "Saved": saved,
    "Recalculated": recalculated
}).loc["2018-01":"2018-08"]

comparison["Difference"] = (
    comparison["Recalculated"] - comparison["Saved"]
)

print(comparison.to_string())