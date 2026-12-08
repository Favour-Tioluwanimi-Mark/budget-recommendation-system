
import pandas as pd

# Load the existing monthly evaluation results
# df = pd.read_csv("results/budget_evaluation.csv")
df = pd.read_csv("results/budget_evaluation_v2.csv")

scenarios = [0.0, 0.5, 1.0]
results = []

for fraction in scenarios:
    adjusted_needs = (
        df["Actual_Needs"]
        + fraction * df["Actual_Unclassified"]
    )

    adjusted_personal_budget = (
        df["Personal_Needs_Budget"]
        + fraction * df["Personal_Unclassified_Budget"]
    )

    personal_covered = (
        adjusted_needs <= adjusted_personal_budget
    )

    baseline_covered = (
        adjusted_needs <= df["Baseline_Needs_Budget"]
    )

    results.append({
        "Assumed_Unclassified_Needs": f"{fraction:.0%}",
        "Personalized_Needs_Coverage": personal_covered.mean(),
        "Baseline_Needs_Coverage": baseline_covered.mean(),
        "Personalized_Months_Covered": personal_covered.sum(),
        "Baseline_Months_Covered": baseline_covered.sum()
    })

summary = pd.DataFrame(results)

summary.to_csv(
    # "results/classification_sensitivity.csv",
    "results/classification_sensitivity_v2.csv",
    index=False
)

print("\nCLASSIFICATION SENSITIVITY RESULTS")
print(summary.to_string(index=False))
