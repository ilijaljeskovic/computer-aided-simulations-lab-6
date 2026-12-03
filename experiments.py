"""Run the experiments of the report.

Replication r of every scenario uses seed BASE_SEED + r, so each number is exactly
reproducible and scenarios can be compared pairwise (same seeds).
"""

import argparse
import csv
import random
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import performance
import sim
from config import Config

BASE_SEED = 10_000
OUT = Path("results")
GRID = np.arange(0, 481)                         # Minutes for the time series
PERIODS = {"offpeak_0_3h": (0, 180), "peak_3_4h": (180, 240),
           "after_4_6h": (240, 360), "closing_6_8h": (360, 480)}

# Each entry specifies the history to record and, when applicable, its capacity parameter.
SERIES = {
    "parking": ("parking_occupancy_history", "park_capacity"),
    "parking_queue": ("parking_queue_length", None),
    "kitchen_busy": ("server_occupied_history", "num_servers"),
    "kitchen_queue": ("food_court_queue_length", None),
    "blocked_servers": ("server_blocked_history", None),
    "service_area": ("service_occupancy_history", "service_capacity"),
    "table_queue": ("table_queue_length", None),
    "dining": ("dining_occupancy_history", "dining_capacity"),
}


def scaled(**p):
    """Changing an activity mean keeps its coefficient of variation fixed."""
    base = Config()
    for mean, sigma in (("mean_cooking_time", "sigma_cooking_time"),
                        ("mean_eat_time", "sigma_eat_time")):
        if mean in p:
            p[sigma] = getattr(base, sigma) * p[mean] / getattr(base, mean)
    return p


def build_scenarios():
    """Returns a list of (experiment, label, x value, parameter overrides) and the label of
    the reference scenario of every experiment (used for the paired differences)."""
    S, refs = [], {}

    # Helper function to add scenarios and identify the reference scenario of each experiment.
    def add(exp, label, x, params, ref=False):
        S.append((exp, label, x, params))
        if ref:
            refs[exp] = label

    add("baseline", "baseline", 0, {}, True)

    # 1. Demand: investigate how shorter interarrival times affect the system.
    for v in (3.5, 2.5, 2.0, 1.5):
        add("demand", f"{v}", v, dict(mean_interarrival=v), v == 2.5)

    # 2. Parking capacity: investigate whether increasing parking spaces
    # moves the bottleneck to another part of the system.
    for v in (30, 50, 80):
        add("parking", f"{v}", v, dict(park_capacity=v), v == 50)

    # 3. Kitchen servers and dining tables: investigate how their combination
    # affects server blocking and system capacity.
    for c in (5, 10):
        for t in (10, 20, 30):
            add("kitchen_tables", f"{c} servers, {t} tables", c * 100 + t,
                dict(num_servers=c, dining_capacity=t), (c, t) == (5, 30))

    # 4. Service area capacity: investigate the effect of changing
    # the buffer size between the kitchen and dining area.
    for v in (1, 10, 30):
        add("service_area", f"{v}", v,
            dict(service_capacity=v, num_servers=10, dining_capacity=15), v == 10)

    # 5. Eating time: investigate how longer meals affect table availability.
    for v in (20, 30, 40):
        add("eating_time", f"{v}", v,
            scaled(mean_eat_time=v, num_servers=10, dining_capacity=20), v == 20)

    # 6. Markov assumptions: compare the original arrival model
    # with exponential interarrival times and a constant arrival rate.
    add("markov", "model as built", 0, {}, True)
    constant = ((0, 480 / 280 / Config.mean_interarrival),)
    add("markov", "exponential times", 1, dict(time_distribution="exponential"))
    add("markov", "constant arrival rate", 2, dict(arrival_profile=constant))
    add("markov", "both", 3, dict(time_distribution="exponential", arrival_profile=constant))

    # 7. Screening: change one parameter at a time by approximately -20% and +20%
    # to identify which parameters have the greatest influence on the results.
    add("screening", "baseline", 0, {}, True)
    screen = [("mean_interarrival", 2.0, 3.0), ("num_servers", 4, 6), ("park_capacity", 40, 60),
              ("dining_capacity", 24, 36), ("service_capacity", 8, 12),
              ("mean_cooking_time", 8, 12), ("mean_eat_time", 16, 24)]
    for i, (name, lo, hi) in enumerate(screen, 1):
        add("screening", f"{name}:low", i, scaled(**{name: lo}))
        add("screening", f"{name}:high", i, scaled(**{name: hi}))

    return S, refs


def step_values(history, times):
    """Value of a right-continuous step function at the requested times."""
    t = np.array([h[0] for h in history])
    v = np.array([h[1] for h in history], dtype=float)

    # Find the most recent recorded event at or before each requested time.
    return v[np.searchsorted(t, times, side="right") - 1]


def one_run(job):
    params, seed = job
    random.seed(seed)
    config = Config(**params)
    st = sim.Simulation(config).run()
    row = performance.flatten_kpis(performance.collect_kpis(st, config))
    row["cars_arrived"] = st["cars_arrived"]
    row["visitors_arrived"] = st["visitors_arrived"]
    row["last_departure_min"] = st["parking_occupancy_history"][-1][0]

    for name in ("cook", "table", "parking"):
        row.setdefault(f"p_wait.{name}", 0.0)

    series = {}
    for name, (key, cap) in SERIES.items():
        values = step_values(st[key], GRID)
        series[name] = values
        h = performance.complete_history(st[key], config.simulation_time)

        # Calculate the average occupancy and percentage of time at full capacity
        # for each period. The overlap calculation accounts for events that happen
        # in the middle of a period rather than exactly at its boundaries.
        for period, (a, b) in PERIODS.items():
            overlap = np.clip(np.minimum(np.append(h[1:, 0], 480), b)
                              - np.maximum(h[:, 0], a), 0, None)
            row[f"period.{period}.{name}.avg"] = float(np.dot(h[:, 1], overlap) / (b - a))
            if cap:
                full = h[:, 1] >= getattr(config, cap)
                row[f"period.{period}.{name}.p_full"] = float(overlap[full].sum() / (b - a))

        # Record whether a capacity-limited resource is full at each minute.
        if cap:
            series[name + "_full"] = (values >= getattr(config, cap)).astype(float)

    return {k: float(v) for k, v in row.items()}, series


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def fmt(x):
    return "" if x is None else f"{x:.6g}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--workers", type=int, default=None)
    args = ap.parse_args()

    OUT.mkdir(exist_ok=True)
    scenarios, refs = build_scenarios()
    keep_series = {"baseline"}

    data, series_rows = {}, []
    cache = {}

    with Pool(args.workers) as pool:
        for exp, label, x, params in scenarios:
            key = repr(sorted(params.items()))

            # Reuse results when two scenarios have identical parameter overrides.
            # Otherwise, run all replications using the same seeds across scenarios.
            if key not in cache:
                cache[key] = pool.map(one_run, [(params, BASE_SEED + r) for r in range(args.reps)],
                                      chunksize=5)

            rows = [r for r, _ in cache[key]]
            data[exp, label] = (x, params, rows)

            # Save detailed time series only for the baseline scenario.
            if exp in keep_series:
                for name in cache[key][0][1]:
                    m = np.array([s[name] for _, s in cache[key]])

                    # Calculate the mean and confidence interval at every minute,
                    # together with the 10th and 90th percentiles across replications.
                    ci = [performance.confidence_interval(m[:, i]) for i in range(len(GRID))]
                    q10, q90 = np.percentile(m, [10, 90], axis=0)
                    series_rows += [[exp, label, name, int(t), fmt(c["mean"]), fmt(c["ci_low"]),
                                     fmt(c["ci_high"]), fmt(q10[i]), fmt(q90[i])]
                                    for i, (t, c) in enumerate(zip(GRID, ci))]

            print(f"{exp:14s} {label}", flush=True)

    metrics = sorted({k for _, _, rows in data.values() for r in rows for k in r})

    # Save the scenario definitions and the individual replication results.
    write_csv(OUT / "scenarios.csv", ["experiment", "scenario", "x", "parameters_changed"],
              [[e, l, x, repr(p) if p else "(none)"] for (e, l), (x, p, _) in data.items()])
    write_csv(OUT / "replications.csv",
              ["experiment", "scenario", "x", "replication", "seed", "parameters"] + metrics,
              [[e, l, x, i, BASE_SEED + i, repr(p)] + [fmt(r.get(m)) for m in metrics]
               for (e, l), (x, p, rows) in data.items() for i, r in enumerate(rows)])

    summary, diffs = [], []
    for (exp, label), (x, _, rows) in data.items():
        ref_rows = data[exp, refs[exp]][2]

        for m in metrics:
            values = [r[m] for r in rows if m in r]
            if not values:
                continue

            c = performance.confidence_interval(values)
            summary.append([exp, label, x, m, len(values), fmt(c["mean"]), fmt(c["ci_low"]),
                            fmt(c["ci_high"])])

            if label != refs[exp]:

                # Compare corresponding replications rather than independent averages.
                # Using the same seed for each scenario allows paired differences
                # to be calculated, reducing the effect of random variation.
                d = [r[m] - q[m] for r, q in zip(rows, ref_rows) if m in r and m in q]
                if len(d) > 1:
                    c = performance.confidence_interval(d)
                    diffs.append([exp, label, refs[exp], m, len(d), fmt(c["mean"]),
                                  fmt(c["ci_low"]), fmt(c["ci_high"])])

    # Export the mean and confidence intervals for every scenario and KPI.
    write_csv(OUT / "summary.csv",
              ["experiment", "scenario", "x", "metric", "n", "mean", "ci_low", "ci_high"], summary)

    # Export the paired differences between each scenario and its reference.
    write_csv(OUT / "differences.csv",
              ["experiment", "scenario", "reference", "metric", "n", "mean_diff", "ci_low",
               "ci_high"], diffs)

    # Export the baseline time series with its confidence intervals and percentiles.
    write_csv(OUT / "timeseries.csv",
              ["experiment", "scenario", "series", "minute", "mean", "ci_low", "ci_high",
               "p10", "p90"], series_rows)

    print("done:", len(data), "scenarios,", args.reps, "replications each")


if __name__ == "__main__":
    main()