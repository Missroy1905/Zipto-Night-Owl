import duckdb, numpy as np, pandas as pd
from scipy import stats

con = duckdb.connect()
for q in open("economics.sql").read().split(";"):
    if q.strip():
        con.execute(q)

o = con.execute("select * from orders_econ").df()
a = pd.read_csv("data/experiment_assignment.csv")
cust = pd.read_csv("data/customers.csv")
LAUNCH = pd.Timestamp("2026-09-28")
o["contrib"] = o.net_revenue - o.rider_cost - 7          # before fixed store cost
pre, post = o[o.created_ist < LAUNCH], o[o.created_ist >= LAUNCH]
night = post[post.band == "night"]

# one row per ASSIGNED user, zeros included
u = a.merge(cust, on="customer_id", how="left").set_index("customer_id")
def add(name, s): u[name] = s.reindex(u.index).fillna(0)
add("pre_orders", pre.groupby("customer_id").size())
add("pre_gmv", pre.groupby("customer_id").gmv.sum())
add("night_orders", night.groupby("customer_id").size())
add("night_gmv", night.groupby("customer_id").gmv.sum())
add("night_margin", night.groupby("customer_id").contrib.sum())
add("night_margin_ref", (night.contrib - night.refund).groupby(night.customer_id).sum())
add("all_orders", post.groupby("customer_id").size())
add("day_orders", post[post.band == "day"].groupby("customer_id").size())
add("all_margin", post.groupby("customer_id").contrib.sum())
u["converted"] = (u.night_orders > 0).astype(float)
T, C = u[u.experiment_group == "free_delivery"], u[u.experiment_group == "control"]

def compare(name, t, c):
    d = t.mean() - c.mean()
    se = np.sqrt(t.var()/len(t) + c.var()/len(c))
    return dict(metric=name, control=c.mean(), free=t.mean(), diff=d,
                ci_low=d-1.96*se, ci_high=d+1.96*se,
                lift_pct=100*d/c.mean(), p=2*stats.norm.sf(abs(d/se)))

def ratio(name, num, den):   # ratio per order, standard error clustered by user (delta method)
    r, v = [], []
    for g in (C, T):
        x, y = g[num], g[den]; R = x.sum()/y.sum()
        r.append(R); v.append((x - R*y).var()/len(g)/y.mean()**2)
    d, se = r[1]-r[0], np.sqrt(sum(v))
    return dict(metric=name, control=r[0], free=r[1], diff=d, ci_low=d-1.96*se,
                ci_high=d+1.96*se, lift_pct=100*d/r[0], p=2*stats.norm.sf(abs(d/se)))

def show(title, rows):
    print("\n==", title, "==")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.4f}"))

print("Group sizes:", len(C), "control,", len(T), "free")
print("Sample ratio p:", round(stats.binomtest(len(T), len(u), 0.5).pvalue, 4))
print("City mix p:", round(stats.chi2_contingency(pd.crosstab(u.city, u.experiment_group))[1], 4))
show("Randomisation check (before launch)", [
    compare("orders per user", T.pre_orders, C.pre_orders),
    ratio("AOV", "pre_gmv", "pre_orders")])
print("\nAvg night delivery fee:", night.merge(a, on="customer_id").groupby("experiment_group").delivery_fee.mean().round(2).to_dict())
show("Effects since launch (per assigned user unless stated)", [
    compare("night conversion", T.converted, C.converted),
    compare("night orders (Q12)", T.night_orders, C.night_orders),
    ratio("night AOV", "night_gmv", "night_orders"),
    compare("night margin per user", T.night_margin, C.night_margin),
    compare("night margin, refunds deducted", T.night_margin_ref, C.night_margin_ref),
    ratio("night margin per order", "night_margin", "night_orders"),
    compare("day orders", T.day_orders, C.day_orders),
    compare("all orders", T.all_orders, C.all_orders),
    compare("all margin per user", T.all_margin, C.all_margin)])

night = night.assign(week=(night.created_ist - LAUNCH).dt.days // 7 + 1)
rows = []
for w, g in night.groupby("week"):
    n = g.groupby("customer_id").size().reindex(u.index).fillna(0)
    rows.append(compare(f"week {w}", n[T.index], n[C.index]))
show("Novelty check: night orders per user by week", rows)

# Sensitivity: spread each city's night store cost over its night orders (both groups share it)
sc = con.execute("select city, cost from store_cost").df().set_index("city").cost
share = night.city.map(sc / night.groupby("city").size())
loaded = (night.contrib - share).groupby(night.customer_id).sum().reindex(u.index).fillna(0)
u["night_margin_store"] = loaded
T, C = u[u.experiment_group == "free_delivery"], u[u.experiment_group == "control"]
show("Sensitivity: night margin with store cost", [
    compare("per user", T.night_margin_store, C.night_margin_store),
    ratio("per order", "night_margin_store", "night_orders")])