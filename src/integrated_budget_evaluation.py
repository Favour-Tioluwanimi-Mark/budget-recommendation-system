
import pandas as pd
import numpy as np

MIN_SAVINGS_RATE = 0.20

# Load monthly spending
monthly = pd.read_csv("results/monthly_spending.csv")
monthly["Month"] = pd.to_datetime(monthly["Month"])
monthly = monthly.sort_values("Month").reset_index(drop=True)

# Load corrected Method 2 classifications
transactions = pd.read_csv("results/classified_transactions_v2.csv")
transactions["Date"] = pd.to_datetime(
    transactions["Date"], format="ISO8601"
)
transactions["Month"] = transactions["Date"].dt.to_period("M")

# Load income
original = pd.read_csv("data/Daily Household Transactions.csv")
original["Date"] = pd.to_datetime(
    original["Date"], format="mixed", dayfirst=True
)
original["Month"] = original["Date"].dt.to_period("M")

income_data = (
    original[original["Income/Expense"] == "Income"]
    .groupby("Month")["Amount"]
    .sum()
)

# Calculate MA6 forecasts
monthly["Forecast"] = (
    monthly["Amount"].rolling(6).mean().shift(1)
)

# Calculate safety buffer using validation data only
validation = monthly[
    (monthly["Month"] >= "2017-07-01") &
    (monthly["Month"] <= "2017-12-01")
].copy()

validation["Underestimation"] = (
    validation["Amount"] - validation["Forecast"]
).clip(lower=0)

buffer = float(
    np.percentile(validation["Underestimation"], 75)
)

print(f"\nValidation safety buffer: INR {buffer:,.2f}")

# Evaluate the held-out test period
test = monthly[
    (monthly["Month"] >= "2018-01-01") &
    (monthly["Month"] <= "2018-08-01")
]

results = []

for _, row in test.iterrows():
    month = row["Month"].to_period("M")
    income = income_data.get(month, float("nan"))

    if pd.isna(income) or income <= 0:
        continue

    forecast = row["Forecast"]
    actual_consumption = row["Amount"]

    # Historical category shares only
    history = transactions[
        (transactions["Month"] < month) &
        (transactions["Budget_Type"] != "Excluded")
    ]

    category_totals = history.groupby("Budget_Type")["Amount"].sum()
    shares = category_totals / category_totals.sum()

    # Actual spending in each Method 2 category
    actual = transactions[
        (transactions["Month"] == month) &
        (transactions["Budget_Type"] != "Excluded")
    ]

    actual_totals = actual.groupby("Budget_Type")["Amount"].sum()

    actual_needs = actual_totals.get("Needs", 0)
    actual_wants = actual_totals.get("Wants", 0)
    actual_major = actual_totals.get("Major Purchases", 0)
    actual_unclassified = actual_totals.get("Unclassified", 0)

    # Verify category reconciliation
    classified_total = (
        actual_needs + actual_wants +
        actual_major + actual_unclassified
    )

    if not np.isclose(
        classified_total, actual_consumption, atol=0.01
    ):
        raise ValueError(
            f"Consumption mismatch in {month}: "
            f"{classified_total:.2f} vs {actual_consumption:.2f}"
        )

    spending_cap = income * (1 - MIN_SAVINGS_RATE)

    methods = [
        ("Original MA6", min(forecast, spending_cap)),
        ("MA6 + Buffer", min(forecast + buffer, spending_cap)),
        ("50/30/20", spending_cap)
    ]

    for method, spending_budget in methods:

        if method == "50/30/20":
            needs_budget = income * 0.50
            wants_budget = income * 0.30
            major_budget = 0.0
            unclassified_budget = 0.0
        else:
            needs_budget = spending_budget * shares.get("Needs", 0)
            wants_budget = spending_budget * shares.get("Wants", 0)
            major_budget = spending_budget * shares.get(
                "Major Purchases", 0
            )
            unclassified_budget = spending_budget * shares.get(
                "Unclassified", 0
            )

        results.append({
            "Month": str(month),
            "Method": method,
            "Income": income,
            "Forecast": forecast,
            "Actual_Consumption": actual_consumption,
            "Actual_Needs": actual_needs,
            "Actual_Wants": actual_wants,
            "Actual_Major_Purchases": actual_major,
            "Actual_Unclassified": actual_unclassified,
            "Spending_Budget": spending_budget,
            "Needs_Budget": needs_budget,
            "Wants_Budget": wants_budget,
            "Major_Purchases_Budget": major_budget,
            "Unclassified_Budget": unclassified_budget,
            "Recommended_Savings": income - spending_budget,
            "Overrun": max(
                0, actual_consumption - spending_budget
            ),
            "Overrun_Occurred": (
                actual_consumption > spending_budget
            ),
            "Needs_Covered": actual_needs <= needs_budget
        })

results_df = pd.DataFrame(results)

results_df.to_csv(
    "results/integrated_budget_evaluation.csv",
    index=False
)

summary = (
    results_df.groupby("Method")
    .agg(
        Months=("Month", "count"),
        Average_Savings=("Recommended_Savings", "mean"),
        Average_Overrun=("Overrun", "mean"),
        Months_With_Overrun=("Overrun_Occurred", "sum"),
        Needs_Coverage=("Needs_Covered", "mean")
    )
    .reset_index()
)

summary.to_csv(
    "results/integrated_budget_summary.csv",
    index=False
)

print("\nINTEGRATED BUDGET EVALUATION")
print(summary.round(4).to_string(index=False))

print("\nMONTHLY NEEDS COVERAGE")
print(
    results_df.pivot(
        index="Month",
        columns="Method",
        values="Needs_Covered"
    ).to_string()
)

print("\nResults saved successfully.")
