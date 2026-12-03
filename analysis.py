# Figures and tables of the report
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

R, FIG, TAB = Path("results"), Path("figures"), Path("results/tables")
FIG.mkdir(exist_ok=True)
TAB.mkdir(exist_ok=True)
S = pd.read_csv(R / "summary.csv")
D = pd.read_csv(R / "differences.csv")
T = pd.read_csv(R / "timeseries.csv")

BLUE, ORANGE, AQUA, VIOLET, GRAY = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#666666"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": .6,
                     "axes.edgecolor": "#999999", "figure.dpi": 130, "legend.frameon": False})


def val(exp, scen, metric):
    r = S[(S.experiment == exp) & (S.scenario.astype(str) == str(scen)) & (S.metric == metric)].iloc[0]
    return r["mean"], r.ci_low, r.ci_high


def done(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name)
    plt.close(fig)


def bars(ax, exp, scens, metric, color=BLUE, offset=0.0, width=0.6, label=None):
    x = np.arange(len(scens)) + offset
    m, lo, hi = np.array([val(exp, s, metric) for s in scens]).T
    ax.bar(x, m, width, color=color, label=label)
    ax.errorbar(x, m, yerr=[m - lo, hi - m], fmt="none", ecolor="#191919", elinewidth=.9, capsize=2.5)


# ---------- Fig. 1: baseline day --------------------------------------------------
def series(name):
    d = T[(T.experiment == "baseline") & (T.series == name)].sort_values("minute")
    return d.minute.values / 60, d["mean"].values, d.p10.values, d.p90.values


fig, axs = plt.subplots(2, 3, figsize=(10, 5.2), sharex=True)
panels = [("parking", "Cars in parking lot (capacity 50)", BLUE, 50),
          ("parking_queue", "Cars waiting for a space", BLUE, None),
          ("kitchen_busy", "Servers cooking (of 5)", ORANGE, 5),
          ("kitchen_queue", "Visitors waiting to be cooked for", ORANGE, None),
          ("dining", "Occupied tables (of 30)", AQUA, 30),
          ("parking_full", "Share of days with parking lot full", BLUE, None)]
for ax, (name, title, col, cap) in zip(axs.flat, panels):
    x, m, lo, hi = series(name)
    ax.plot(x, m, color=col, lw=1.6)
    if name != "parking_full":
        ax.fill_between(x, lo, hi, color=col, alpha=.18, lw=0)
    if cap:
        ax.axhline(cap, color=GRAY, lw=.8, ls="--")
    ax.set_title(title, fontsize=9, loc="left")
    for a, b in ((3, 4), (4, 6)):
        ax.axvspan(a, b, color="#f2a600", alpha=.10 if a == 4 else .20, lw=0)
for ax in axs[1]:
    ax.set_xlabel("hours since opening")
fig.suptitle("Baseline day: mean of 200 replications, band = 10th-90th percentile; "
             "shading = peak (3-4 h) and intermediate (4-6 h) arrivals", fontsize=9, x=.01, ha="left")
done(fig, "fig1_baseline_day.png")

# ---------- Fig. 2: parking size moves the bottleneck ------------------------------
fig, axs = plt.subplots(1, 3, figsize=(10, 3.2))
sc = [30, 50, 80]
w = .36
for ax, (m1, m2, title) in zip(axs[:2], (("parking_wait_time.mean", "food_court_wait_time.mean",
                                          "Mean waiting time (min)"),
                                         ("total_time_in_system.mean", "total_time_in_system.p95",
                                          "Time in the mall (min)"))):
    bars(ax, "parking", sc, m1, BLUE, -w / 2, w, "waiting for parking" if "park" in m1 else "mean")
    bars(ax, "parking", sc, m2, ORANGE if "food" in m2 else VIOLET, w / 2, w,
         "waiting for a cook" if "food" in m2 else "95th percentile")
    ax.set_xticks(range(3), [f"{s} spaces" for s in sc])
    ax.set_title(title, loc="left", fontsize=9)
    ax.legend(fontsize=8)
bars(axs[2], "parking", sc, "visitors_per_hour", AQUA)
axs[2].set_xticks(range(3), [f"{s} spaces" for s in sc])
axs[2].set_title("Visitors served per hour", loc="left", fontsize=9)
for ax in axs:
    ax.grid(axis="x", visible=False)
done(fig, "fig2_parking.png")

# ---------- Fig. 3: kitchen speed x tables ---------------------------------------
fig, axs = plt.subplots(1, 3, figsize=(10, 3.2))
tabs = [10, 20, 30]
for ax, (metric, title) in zip(axs, (("dining.saturation_probability", "Share of time all tables are taken"),
                                     ("servers_blocked.avg_occupancy", "Average number of blocked servers"),
                                     ("total_time_in_system.mean", "Mean time in the mall (min)"))):
    for c, col, off in ((5, BLUE, -w / 2), (10, ORANGE, w / 2)):
        bars(ax, "kitchen_tables", [f"{c} servers, {t} tables" for t in tabs], metric, col, off, w,
             f"{c} servers")
    ax.set_xticks(range(3), [f"{t} tables" for t in tabs])
    ax.set_title(title, loc="left", fontsize=9)
    ax.grid(axis="x", visible=False)
axs[0].legend(fontsize=8)
done(fig, "fig3_kitchen_tables.png")

# ---------- Fig. 4: service area and eating time ---------------------------------
fig, axs = plt.subplots(1, 3, figsize=(10, 3.2))
sa = [1, 10, 30]
bars(axs[0], "service_area", sa, "servers_blocked.avg_occupancy", ORANGE)
axs[0].set_title("Blocked servers (10 servers, 15 tables)", loc="left", fontsize=9)
bars(axs[1], "service_area", sa, "food_court_wait_time.mean", ORANGE, -w / 2, w, "wait for a cook")
bars(axs[1], "service_area", sa, "table_wait_from_ready.mean", BLUE, w / 2, w, "wait for a table")
axs[1].set_title("Mean waits (min)", loc="left", fontsize=9)
axs[1].legend(fontsize=8)
for ax in axs[:2]:
    ax.set_xticks(range(3), [f"service area {s}" for s in sa], fontsize=8)
    ax.grid(axis="x", visible=False)
et = [20, 30, 40]
bars(axs[2], "eating_time", et, "total_time_in_system.mean", BLUE)
axs[2].set_xticks(range(3), [f"{e} min" for e in et])
axs[2].set_title("Time in mall vs mean eating time (min)", loc="left", fontsize=9)
axs[2].grid(axis="x", visible=False)
done(fig, "fig4_service_area_eating.png")

# ---------- Fig. 5: Markov assumptions ---------------------------------------------
fig, axs = plt.subplots(1, 3, figsize=(10, 3.2))
labs = ["model as built", "exponential times", "constant arrival rate", "both"]
names = ["as built", "exponential\ntimes", "constant\narrival rate", "both"]
for ax, (metric, title) in zip(axs, (("total_time_in_system.mean", "Mean time in the mall (min)"),
                                     ("total_time_in_system.p95", "95th percentile (min)"),
                                     ("parking.saturation_probability", "Share of time the lot is full"))):
    m, lo, hi = np.array([val("markov", s, metric) for s in labs]).T
    ax.bar(range(4), m, color=[BLUE, ORANGE, AQUA, VIOLET], width=.6)
    ax.errorbar(range(4), m, yerr=[m - lo, hi - m], fmt="none", ecolor="#191919", elinewidth=.9, capsize=3)
    ax.set_xticks(range(4), names, fontsize=8)
    ax.set_title(title, loc="left", fontsize=9)
    ax.grid(axis="x", visible=False)
done(fig, "fig5_markov.png")

# ---------- Fig. 6: screening ---------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
names = ["mean_interarrival", "num_servers", "mean_cooking_time", "park_capacity", "mean_eat_time",
         "dining_capacity", "service_capacity"]
pretty = {"mean_interarrival": "time between cars", "num_servers": "kitchen servers",
          "mean_cooking_time": "cooking time", "park_capacity": "parking spaces",
          "mean_eat_time": "eating time", "dining_capacity": "tables",
          "service_capacity": "service-area size"}
SCR = D[D.experiment == "screening"]
for ax, (metric, title) in zip(axs, (("total_time_in_system.mean", "Change in mean time in the mall (min)"),
                                     ("parking.saturation_probability", "Change in share of time the lot is full"))):
    d = SCR[SCR.metric == metric].set_index("scenario")
    order = sorted(names, key=lambda n: -max(abs(d.loc[n + ":low", "mean_diff"]), abs(d.loc[n + ":high", "mean_diff"])))
    for i, n in enumerate(order[::-1]):
        for side, col, off, lab in (("low", BLUE, -.18, "-20 %"), ("high", ORANGE, .18, "+20 %")):
            r = d.loc[f"{n}:{side}"]
            ax.barh(i + off, r.mean_diff, height=.32, color=col, label=lab if i == 0 else None)
            ax.plot([r.ci_low, r.ci_high], [i + off] * 2, color="#191919", lw=.8)
    ax.set_yticks(range(len(order)), [pretty[n] for n in order[::-1]])
    ax.axvline(0, color="#999999", lw=.8)
    ax.set_title(title, loc="left", fontsize=9)
    ax.grid(axis="y", visible=False)
axs[0].legend(loc="lower right")
done(fig, "fig6_screening.png")


# ---------- tables ------------------------------------------------------------------
def md(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def cell(exp, scen, metric, nd):
    m, lo, hi = val(exp, scen, metric)
    return f"{m:.{nd}f} ± {(hi - lo) / 2:.{nd}f}"


COLS = [("parking.saturation_probability", "P(lot full)", 2),
        ("parking_wait_time.mean", "parking wait (min)", 1),
        ("food_court_wait_time.mean", "cook wait (min)", 1),
        ("dining.saturation_probability", "P(tables full)", 2),
        ("servers_blocked.avg_occupancy", "blocked servers", 2),
        ("total_time_in_system.mean", "time in mall, mean (min)", 1),
        ("total_time_in_system.p95", "time in mall, p95 (min)", 1),
        ("visitors_per_hour", "visitors/h", 1)]


def table(exp, scens, names, first):
    rows = [[n] + [cell(exp, s, m, nd) for m, _, nd in COLS] for s, n in zip(scens, names)]
    (TAB / f"{exp}.md").write_text(md([first] + [c for _, c, _ in COLS], rows))


table("demand", [3.5, 2.5, 2.0, 1.5], ["3.5 (quiet)", "2.5 (baseline)", "2.0 (+25 % traffic)", "1.5 (+67 % traffic)"],
      "mean gap between cars (min)")
table("parking", [30, 50, 80], ["30", "50 (baseline)", "80"], "parking spaces")
ks = [f"{c} servers, {t} tables" for c in (5, 10) for t in (10, 20, 30)]
table("kitchen_tables", ks, [k + (" (baseline)" if k == "5 servers, 30 tables" else "") for k in ks], "scenario")
table("service_area", [1, 10, 30], ["1", "10", "30"], "service-area capacity")
table("eating_time", [20, 30, 40], ["20", "30", "40"], "mean eating time (min)")
table("markov", ["model as built", "exponential times", "constant arrival rate", "both"],
      ["model as built", "exponential times", "constant arrival rate", "both"], "scenario")

# baseline table
BL = [("cars_arrived", "Cars arriving per day", 1), ("visitors_arrived", "Visitors arriving per day", 1),
      ("parking.avg_utilization", "Parking utilisation", 3),
      ("parking.saturation_probability", "Share of time the lot is full", 3),
      ("p_wait.parking", "Share of cars that wait for a space", 3),
      ("parking_wait_time.mean", "Mean wait for a space (min)", 1),
      ("servers_busy.avg_utilization", "Servers cooking (mean utilisation)", 3),
      ("food_court_wait_time.mean", "Mean wait for a cook (min)", 1),
      ("food_court_wait_time.p95", "95th percentile wait for a cook (min)", 1),
      ("dining.avg_utilization", "Table utilisation", 3),
      ("dining.saturation_probability", "Share of time all tables are taken", 3),
      ("servers_blocked.avg_occupancy", "Blocked servers (mean)", 3),
      ("total_time_in_system.mean", "Mean time in the mall (min)", 1),
      ("total_time_in_system.median", "Median time in the mall (min)", 1),
      ("total_time_in_system.p95", "95th percentile time in the mall (min)", 1),
      ("visitors_per_hour", "Visitors served per hour", 1)]
(TAB / "baseline.md").write_text(md(["Metric", "Mean ± half-width of 95 % CI"],
                                    [[n, cell("baseline", "baseline", m, nd)] for m, n, nd in BL]))


# screening table
def dcell(metric, scen, nd):
    r = SCR[(SCR.metric == metric) & (SCR.scenario == scen)].iloc[0]
    star = "" if (r.ci_low > 0 or r.ci_high < 0) else " (n.s.)"
    return f"{r.mean_diff:+.{nd}f} [{r.ci_low:+.{nd}f}, {r.ci_high:+.{nd}f}]{star}"


vals = {"mean_interarrival": "2.0 / 3.0", "num_servers": "4 / 6", "mean_cooking_time": "8 / 12",
        "park_capacity": "40 / 60", "mean_eat_time": "16 / 24", "dining_capacity": "24 / 36",
        "service_capacity": "8 / 12"}
rows = []
for n in names:
    rows.append([pretty[n], vals[n], dcell("total_time_in_system.mean", n + ":low", 1),
                 dcell("total_time_in_system.mean", n + ":high", 1),
                 dcell("parking.saturation_probability", n + ":low", 2),
                 dcell("parking.saturation_probability", n + ":high", 2)])
(TAB / "screening.md").write_text(md(
    ["parameter", "values (−20 % / +20 %)", "Δ time in mall, −20 %", "Δ time in mall, +20 %",
     "Δ P(lot full), −20 %", "Δ P(lot full), +20 %"], rows))
print("figures:", sorted(p.name for p in FIG.glob("*.png")))
print("tables:", sorted(p.name for p in TAB.glob("*.md")))
