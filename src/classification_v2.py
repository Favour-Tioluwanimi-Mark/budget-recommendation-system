
import pandas as pd

# Method 2: Note-assisted transaction classification
# Method 1 results remain unchanged.

EXCLUDED = {
    "investment", "recurring deposit",
    "public provident fund", "money transfer"
}

NEEDS_CATEGORIES = {
    "cook", "documents", "education", "health",
    "rent", "maid", "garbage disposal",
    "water (jar /tanker)"
}

WANTS_CATEGORIES = {
    "beauty", "culture", "festivals", "gift",
    "grooming", "self-development",
    "social life", "tourism"
}

SUBCATEGORY_RULES = {
    "food": {
        "needs": {
            "grocery", "milk", "fruits", "vegetables",
            "flour mill", "eggs", "bread", "water",
            "onions", "curd", "potato", "breakfast"
        },
        "wants": {
            "eating out", "ice cream", "sweets",
            "chocolate", "snacks", "tea",
            "biscuits", "beverage", "rajgira ladu"
        }
    },
    "family": {
        "needs": {"exam fee", "medicine"},
        "wants": {"gift", "makeup"}
    },
    "household": {
        "needs": {"kirana", "toiletries", "kitchen"},
        "wants": {"home decor"}
    },
    "subscription": {
        "needs": {
            "mobile service provider", "wifi internet service",
            "mahanagar gas"
        },
        "wants": {
            "netflix", "amazon prime", "hotstar",
            "ott platform", "kindle unlimited",
            "audible", "cable tv", "tata sky"
        }
    },
    "transportation": {
        "needs": {"taxi", "train", "auto", "bus", "petrol"},
        "wants": {"ropeway"}
    },
    "apparel": {
        "needs": {"laundry"},
        "wants": {"accessories"}
    }
}

# Specific notes that provide clearer evidence.
# Ambiguous motorcycle installments remain Unclassified.
NOTE_RULES = {
    "Needs": [
        "washing machine",
        "water purifier",
        "aqugurad",
        "kitchen fan",
        "installation+ repair",
        "income tax filing",
        "internet renewal",
        "inverter battery",
        "atm charge",
        "blanket sewing"
    ],
    "Wants": [
        "restaurant",
        "bbq",
        "home food delivery",
        "earphones",
        "saree",
        "32 inch tv",
        "netflix",
        "ice cream"
    ]
}

# Major purchases are tracked separately from Needs and Wants.
# These transactions remain included in total consumption.
MAJOR_PURCHASE_NOTES = {
    "two wheeler bikedelux",
    "lg washing machine",
    "metz 32 inch tv",
    "aqugurad water purifier",
    "exide inverter battery"
}

def is_major_purchase(category, subcategory, note):
    note = "" if pd.isna(note) else str(note).strip().lower()

    return any(
        keyword in note
        for keyword in MAJOR_PURCHASE_NOTES
    )

def classify_transaction(category, subcategory, note):
    category = str(category).strip().lower()
    subcategory = (
        "" if pd.isna(subcategory)
        else str(subcategory).strip().lower()
    )
    note = "" if pd.isna(note) else str(note).strip().lower()

    if category in EXCLUDED:
        return "Excluded"

    
    if is_major_purchase(category, subcategory, note):
        return "Major Purchases"
    if category in NEEDS_CATEGORIES:
        return "Needs"

    if category in WANTS_CATEGORIES:
        return "Wants"

    # Apply note rules before subcategory rules.
    for budget_type, keywords in NOTE_RULES.items():
        if any(keyword in note for keyword in keywords):
            return budget_type

    rules = SUBCATEGORY_RULES.get(category, {})

    if subcategory in rules.get("needs", set()):
        return "Needs"

    if subcategory in rules.get("wants", set()):
        return "Wants"

    return "Unclassified"


df = pd.read_csv("data/Daily Household Transactions.csv")

df["Date"] = pd.to_datetime(
    df["Date"], format="mixed", dayfirst=True
)

df = df[
    (df["Date"] >= "2015-01-01") &
    (df["Date"] < "2018-09-01") &
    (df["Income/Expense"] == "Expense")
].copy()

df["Budget_Type"] = df.apply(
    lambda row: classify_transaction(
        row["Category"],
        row["Subcategory"],
        row["Note"]
    ),
    axis=1
)

df.to_csv(
    "results/classified_transactions_v2.csv",
    index=False
)

print("\nMETHOD 2 CLASSIFICATION SUMMARY")
print(df.groupby("Budget_Type")["Amount"].agg(["count", "sum"]))

test = df[
    (df["Date"] >= "2018-01-01") &
    (df["Date"] < "2018-09-01")
]

consumption = test[
    test["Budget_Type"] != "Excluded"
]

unclassified = consumption[
    consumption["Budget_Type"] == "Unclassified"
]

print(
    "\nTest-period unclassified spending:",
    f"{100 * unclassified['Amount'].sum() / consumption['Amount'].sum():.2f}%"
)


print("\nTEST-PERIOD CLASSIFICATION BREAKDOWN")

summary = (
    consumption.groupby("Budget_Type")["Amount"]
    .sum()
    .sort_values(ascending=False)
)

total = consumption["Amount"].sum()

for budget_type, amount in summary.items():
    print(
        f"{budget_type}: INR {amount:,.2f} "
        f"({amount / total * 100:.2f}%)"
    )

print(
    f"\nClearly categorized spending: "
    f"{(1 - summary.get('Unclassified', 0) / total) * 100:.2f}%"
)
