
import pandas as pd

original = pd.read_csv("data/Daily Household Transactions.csv")
classified = pd.read_csv("results/classified_transactions_v2.csv")

for df in [original, classified]:
    df["Date"] = pd.to_datetime(
        df["Date"], format="mixed", dayfirst=True
    )
    df["Month"] = df["Date"].dt.to_period("M")

excluded = {
    "investment", "recurring deposit",
    "public provident fund", "money transfer"
}

original = original[
    (original["Income/Expense"] == "Expense") &
    (original["Date"] >= "2018-01-01") &
    (original["Date"] < "2018-09-01") &
    (~original["Category"].str.strip().str.lower().isin(excluded))
]

classified = classified[
    (classified["Date"] >= "2018-01-01") &
    (classified["Date"] < "2018-09-01") &
    (classified["Budget_Type"] != "Excluded")
]

print("\nORIGINAL SPENDING BY CATEGORY")
print(
    original.groupby(["Month", "Category"])["Amount"]
    .sum().to_string()
)

print("\nCLASSIFIED SPENDING BY CATEGORY")
print(
    classified.groupby(["Month", "Category"])["Amount"]
    .sum().to_string()
)

print("\nTOTALS")
print("Original:", original["Amount"].sum())
print("Classified:", classified["Amount"].sum())
