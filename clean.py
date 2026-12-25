import pandas as pd

o = pd.read_csv("data/orders.csv")
print("raw", len(o))

# 1. Legacy POS times are UTC (end in Z), app times are already IST
utc = o.created_at.str.endswith("Z")
t = pd.to_datetime(o.created_at.str.rstrip("Z"), format="mixed")
o["created_ist"] = t + pd.to_timedelta(utc.astype(int) * 330, unit="m")
print("UTC rows", utc.sum())

# 2. City spellings
o["city"] = o.city.str.strip().str.lower().replace({
    "bombay": "mumbai", "bangalore": "bengaluru", "blr": "bengaluru",
    "gurgaon": "gurugram", "hyd": "hyderabad"}).str.title()

# 3. Duplicates
dup = o.duplicated(["order_id", "status"])
print("duplicates", dup.sum())
o = o[~dup]

# 4. Test orders
print("test rows", o.is_test.sum())
o = o[~o.is_test]

# 5. Link refund rows to their original order
o["original_order_id"] = o.order_id.str.replace("-R", "", regex=False)

print(o.status.value_counts())
o.to_parquet("data/orders_clean.parquet", index=False)