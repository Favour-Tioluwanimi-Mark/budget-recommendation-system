
import pandas as pd

MIN_SAVINGS_RATE = 0.20

# Load original monthly spending and Method 2 classifications
monthly = pd.read_csv("results/monthly_spending.csv")
monthly["Month"] = pd.to_datetime(monthly["Month"])

transactions = pd.read_csv("results/classified_transactions_v2.csv")
transactions["Date"] = pd.to_datetime(
    transactions["Date"], format="ISO8601"
)
transactions["Month"] = transactions["Date"].dt.to_period("M")

# Load monthly income
original = pd.read_csv("data/Daily Household Transactions.csv")
original["Date"] = pd.to_datetime(
    original["Date"], format="mixed", dayfirst=True
)
original["Month"] = original["Date"].dt.to_period("M")

income_data = original[
    original["Income/Expense"] == "Income"
].groupby("Month")["Amount"].sum()

# Same selected MA6 forecast as Method 1
monthly["Forecast"] = (
    monthly["Amount"].rolling(6).mean().shift(1)
)

results = []

test_months = monthly[
    (monthly["Month"] >= "2018-01-01") &
    (monthly["Month"] < "2018-09-01")
]

for _, row in test_months.iterrows():

    month = row["Month"].to_period("M")
    forecast = row["Forecast"]
    actual_consumption = row["Amount"]
    income = income_data.get(month, float("nan"))

    if pd.isna(income) or income <= 0:
        continue

    # Historical spending only, avoiding future information
    history = transactions[
        (transactions["Month"] < month) &
        (transactions["Budget_Type"] != "Excluded")
    ]

    category_totals = history.groupby(
        "Budget_Type"
    )["Amount"].sum()

    shares = category_totals / category_totals.sum()

    # Personalized budget
    spending_cap = income * (1 - MIN_SAVINGS_RATE)
    personal_spending = min(forecast, spending_cap)

    personal_needs = personal_spending * shares.get("Needs", 0)
    personal_wants = personal_spending * shares.get("Wants", 0)
    personal_major = personal_spending * shares.get(
        "Major Purchases", 0
    )
    personal_unclassified = personal_spending * shares.get(
        "Unclassified", 0
    )
    personal_savings = income - personal_spending

    # Traditional 50/30/20 baseline
    baseline_needs = income * 0.50
    baseline_wants = income * 0.30
    baseline_savings = income * 0.20
    baseline_spending = baseline_needs + baseline_wants

    # Actual spending by category
    actual = transactions[
        (transactions["Month"] == month) &
        (transactions["Budget_Type"] != "Excluded")
    ]

    actual_totals = actual.groupby(
        "Budget_Type"
    )["Amount"].sum()

    actual_needs = actual_totals.get("Needs", 0)
    actual_wants = actual_totals.get("Wants", 0)
    actual_major = actual_totals.get("Major Purchases", 0)
    actual_unclassified = actual_totals.get("Unclassified", 0)

    results.append({
        "Month": str(month),
        "Income": income,
        "Forecast": forecast,
        "Actual_Consumption": actual_consumption,

        "Actual_Needs": actual_needs,
        "Actual_Wants": actual_wants,
        "Actual_Major_Purchases": actual_major,
        "Actual_Unclassified": actual_unclassified,

        "Personal_Consumption_Budget": personal_spending,
        "Baseline_Consumption_Budget": baseline_spending,

        "Personal_Needs_Budget": personal_needs,
        "Personal_Wants_Budget": personal_wants,
        "Personal_Major_Purchases_Budget": personal_major,
        "Personal_Unclassified_Budget": personal_unclassified,

        "Baseline_Needs_Budget": baseline_needs,
        "Baseline_Wants_Budget": baseline_wants,

        "Personal_Savings": personal_savings,
        "Baseline_Savings": baseline_savings,

        "Personal_Overrun": max(
            0, actual_consumption - personal_spending
        ),
        "Baseline_Overrun": max(
            0, actual_consumption - baseline_spending
        ),

        "Personal_Needs_Covered": (
            actual_needs <= personal_needs
        ),
        "Baseline_Needs_Covered": (
            actual_needs <= baseline_needs
        )
    })

results_df = pd.DataFrame(results)

# Verify Method 2 category totals against original monthly spending
category_columns = [
    "Actual_Needs",
    "Actual_Wants",
    "Actual_Major_Purchases",
    "Actual_Unclassified"
]

results_df["Classified_Consumption"] = (
    results_df[category_columns].sum(axis=1)
)

results_df["Consumption_Difference"] = (
    results_df["Classified_Consumption"]
    - results_df["Actual_Consumption"]
)

max_difference = results_df["Consumption_Difference"].abs().max()

print("\nMAXIMUM CONSUMPTION DIFFERENCE:")
print(f"INR {max_difference:,.2f}")

if max_difference > 0.01:
    print("\nMONTHLY RECONCILIATION DETAILS")
    print(results_df[[
        "Month",
        "Actual_Consumption",
        "Classified_Consumption",
        "Consumption_Difference"
    ]].to_string(index=False))

    raise ValueError("Consumption totals do not match.")

results_df.to_csv(
    "results/budget_evaluation_v2.csv",
    index=False
)

print("\nMETHOD 2 BUDGET EVALUATION")

print(results_df[[
    "Month",
    "Actual_Consumption",
    "Actual_Needs",
    "Actual_Major_Purchases",
    "Actual_Unclassified",
    "Personal_Needs_Budget",
    "Personal_Needs_Covered"
]].to_string(index=False))

print("\nEVALUATION SUMMARY")

print(
    "Personalized needs coverage:",
    f"{results_df['Personal_Needs_Covered'].mean():.2%}"
)
print(
    "Baseline needs coverage:",
    f"{results_df['Baseline_Needs_Covered'].mean():.2%}"
)

print(
    "Average personalized overrun: INR",
    f"{results_df['Personal_Overrun'].mean():,.2f}"
)
print(
    "Average baseline overrun: INR",
    f"{results_df['Baseline_Overrun'].mean():,.2f}"
)

print(
    "Average personalized savings allocation: INR",
    f"{results_df['Personal_Savings'].mean():,.2f}"
)

print(
    "Average baseline savings allocation: INR",
    f"{results_df['Baseline_Savings'].mean():,.2f}"
)

total_consumption = results_df["Actual_Consumption"].sum()

print(
    "Unclassified share of test consumption:",
    f"{results_df['Actual_Unclassified'].sum() / total_consumption:.2%}"
)

print(
    "Major purchases share of test consumption:",
    f"{results_df['Actual_Major_Purchases'].sum() / total_consumption:.2%}"
)

print(
    "Combined major purchases and unclassified share:",
    f"{(results_df['Actual_Major_Purchases'].sum() + results_df['Actual_Unclassified'].sum()) / total_consumption:.2%}"
)

print("\nSaved results/budget_evaluation_v2.csv")
