import numpy as np
import matplotlib.pyplot as plt
import scipy.stats


# HELPERS 

def complete_history(history, simulation_time):
    """
    Ensure the history includes the end of the simulation.
    The last recorded value is assumed to remain constant
    until simulation_time.
    """
    history = sorted(history, key=lambda x: x[0])

    if not history:
        history = [(0, 0)]

    if history[0][0] > 0:
        history.insert(0, (0, history[0][1]))

    if history[-1][0] < simulation_time:
        history.append((simulation_time, history[-1][1]))

    # keep the last value recorded at each instant; ignore events after closing time
    last = {}
    for t, value in history:
        if t <= simulation_time:
            last[t] = value

    # In a drained run the last event is after closing, so the step function must be closed
    # explicitly: the value in force at closing time holds until simulation_time.
    if simulation_time not in last:
        last[simulation_time] = list(last.values())[-1]

    return np.array(list(last.items()), dtype=float)


def time_weighted_average(history, simulation_time):
    """Calculate the time-weighted average of a history."""
    if simulation_time <= 0:
        return 0

    times = history[:, 0]
    values = history[:, 1]

    dt = np.diff(times)

    return np.sum(values[:-1] * dt) / simulation_time


def calculate_resource_kpis(history, capacity, simulation_time):
    """Calculate utilization and saturation metrics."""

    history = complete_history(history, simulation_time)

    times = history[:, 0]
    occupancy = history[:, 1]

    if simulation_time <= 0 or capacity <= 0:
        return {
            "avg_occupancy": 0,
            "avg_utilization": 0,
            "saturation_probability": 0,
            "max_occupancy": max(occupancy)
        }

    dt = np.diff(times)

    avg_occupancy = np.sum(occupancy[:-1] * dt) / simulation_time

    saturation_time = np.sum(
        dt[occupancy[:-1] >= capacity]
    )

    return {
        "avg_occupancy": avg_occupancy,
        "avg_utilization": avg_occupancy / capacity,
        "saturation_probability": saturation_time / simulation_time,
        "max_occupancy": np.max(occupancy)
    }


def calculate_queue_kpis(history, simulation_time):
    """Calculate average and maximum queue length."""

    history = complete_history(history, simulation_time)

    return {
        "avg_length": time_weighted_average(history, simulation_time),
        "max_length": np.max(history[:, 1])
    }


# KPI COLLECTION

def collect_kpis(statistics, config):

    results = {}

    simulation_time = config.simulation_time

    # RESOURCE UTILIZATION

    resources = {
        "parking": (
            "parking_occupancy_history",
            config.park_capacity
        ),
        "dining": (
            "dining_occupancy_history",
            config.dining_capacity
        ),
        "service": (
            "service_occupancy_history",
            config.service_capacity
        ),
        # kitchen servers: cooking / holding a finished meal (blocked) / either
        "servers_busy": (
            "server_busy_history",
            config.num_servers
        ),
        "servers_blocked": (
            "server_blocked_history",
            config.num_servers
        ),
        "servers_occupied": (
            "server_occupied_history",
            config.num_servers
        )
    }

    results["resources"] = {}

    for name, (history_key, capacity) in resources.items():

        history = complete_history(
            statistics[history_key],
            simulation_time
        )

        results["resources"][name] = calculate_resource_kpis(
            history, capacity, simulation_time
        )

    # QUEUE PERFORMANCE

    queue_types = [
        "parking_queue_length",
        "food_court_queue_length",
        "service_queue_length",
        "table_queue_length"
    ]

    results["queues"] = {}

    for queue in queue_types:

        if queue in statistics:

            results["queues"][queue] = calculate_queue_kpis(
                statistics[queue],
                simulation_time
            )

    # WAITING AND SOJOURN TIMES

    time_kpis = [
        "parking_wait_time",
        "parking_duration",
        "total_time_in_system",
        "food_court_wait_time",
        "table_wait_from_order",
        "table_wait_from_ready"
    ]

    results["times"] = {}

    for kpi in time_kpis:

        values = statistics[kpi]

        if len(values) > 0:

            results["times"][kpi] = {
                "mean": np.mean(values),
                "median": np.median(values),
                "p95": np.percentile(values, 95)
            }

    # THROUGHPUT

    results["cars_served"] = statistics["cars_served"]
    results["visitors_served"] = statistics["visitors_served"]

    if simulation_time > 0:

        # rates count only departures up to closing time
        results["cars_per_hour"] = (
            statistics["cars_served_by_close"] / simulation_time * 60
        )

        results["visitors_per_hour"] = (
            statistics["visitors_served_by_close"] / simulation_time * 60
        )

    # share of cars / visitors that had to wait at all
    results["wait_probability"] = {
        name: float(np.mean(np.asarray(statistics[key]) > 1e-9))
        for name, key in (("parking", "parking_wait_time"),
                          ("cook", "food_court_wait_time"),
                          ("table", "table_wait_from_ready"))
        if statistics[key]
    }

    return results


# PLOTS FOR A SINGLE SIMULATION

def plot_utilization(statistics, config):

    simulation_time = config.simulation_time

    resources = {
        "Parking": (
            "parking_occupancy_history",
            config.park_capacity
        ),
        "Dining area": (
            "dining_occupancy_history",
            config.dining_capacity
        ),
        "Service area": (
            "service_occupancy_history",
            config.service_capacity
        )
    }

    plt.figure(figsize=(11, 5))

    for name, (history_key, capacity) in resources.items():

        history = complete_history(
            statistics[history_key],
            simulation_time
        )

        times = history[:, 0]
        occupancy = history[:, 1]

        utilization = occupancy / capacity * 100

        plt.step(
            times,
            utilization,
            where="post",
            label=name
        )

    plt.xlabel("Time")
    plt.ylabel("Utilization (%)")
    plt.title("Resource utilization over time")
    plt.ylim(bottom=0)
    plt.grid()
    plt.legend()
    plt.tight_layout()
    plt.show()


def plot_queues(statistics, config):

    queue_types = {
        "Parking": "parking_queue_length",
        "Cooking": "food_court_queue_length",
        "Service area": "service_queue_length",
        "Dining tables": "table_queue_length"
    }

    plt.figure(figsize=(11, 5))

    for name, key in queue_types.items():

        if key not in statistics:
            continue

        history = complete_history(
            statistics[key],
            config.simulation_time
        )

        times = history[:, 0]
        lengths = history[:, 1]

        plt.step(
            times,
            lengths,
            where="post",
            label=name
        )

    plt.xlabel("Time")
    plt.ylabel("Queue length")
    plt.title("Queue lengths over time")
    plt.grid()
    plt.legend()
    plt.tight_layout()
    plt.show()


def plot_time_distributions(statistics):

    time_kpis = [
        "total_time_in_system",
        "parking_wait_time",
        "food_court_wait_time",
        "table_wait_from_order",
        "table_wait_from_ready"
    ]

    for kpi in time_kpis:

        values = statistics[kpi]

        if not values:
            continue

        plt.figure(figsize=(8, 4))

        plt.hist(values, bins=30)

        plt.xlabel("Time")
        plt.ylabel("Frequency")
        plt.title(kpi.replace("_", " ").title())

        plt.grid()
        plt.tight_layout()
        plt.show()


def plot_run(statistics, config):

    plot_utilization(statistics, config)
    plot_queues(statistics, config)
    plot_time_distributions(statistics)


# CONFIDENCE INTERVALS ACROSS REPLICATIONS


def flatten_kpis(results):
    """Convert nested KPI results into a flat dictionary."""

    flat = {}

    for resource, values in results["resources"].items():

        for metric, value in values.items():
            flat[f"{resource}.{metric}"] = value

    for queue, values in results["queues"].items():

        for metric, value in values.items():
            flat[f"{queue}.{metric}"] = value

    for category, values in results["times"].items():

        for metric, value in values.items():
            flat[f"{category}.{metric}"] = value

    for name, value in results["wait_probability"].items():
        flat[f"p_wait.{name}"] = value

    flat["cars_per_hour"] = results["cars_per_hour"]
    flat["visitors_per_hour"] = results["visitors_per_hour"]
    flat["cars_served"] = results["cars_served"]
    flat["visitors_served"] = results["visitors_served"]

    return flat


def confidence_interval(values, confidence=0.95):

    values = np.asarray(values, dtype=float)

    n = len(values)

    mean = np.mean(values)

    if n < 2:
        return {
            "mean": mean,
            "ci_low": None,
            "ci_high": None
        }

    # Use Student's t distribution when SciPy is available.
    try:
        from scipy.stats import t
        critical_value = t.ppf(
            (1 + confidence) / 2,
            df=n - 1
        )
    except ImportError:
        # Normal approximation fallback.
        critical_value = 1.96

    margin = critical_value * np.std(values, ddof=1) / np.sqrt(n)

    return {
        "mean": mean,
        "ci_low": mean - margin,
        "ci_high": mean + margin
    }


def summarize_replications(replication_results):

    flattened = [
        flatten_kpis(result)
        for result in replication_results
    ]

    metrics = flattened[0].keys()

    summary = {}

    for metric in metrics:

        values = [
            result[metric]
            for result in flattened
            if metric in result
        ]

        summary[metric] = confidence_interval(values)

    return summary


# SCENARIO COMPARISON

def plot_scenario_comparison(scenarios, metric):

    """
    scenarios example:
    {
        "Baseline": [result1, result2, result3],
        "More tables": [result1, result2, result3]
    }

    metric example:
    "parking.avg_utilization"
    "total_time_in_system.mean"
    "table_queue_length.avg_length"
    """

    names = []
    means = []
    errors = []

    for name, replications in scenarios.items():

        summary = summarize_replications(replications)

        if metric not in summary:
            continue

        values = summary[metric]

        if values["ci_low"] is None:
            continue

        names.append(name)
        means.append(values["mean"])

        errors.append([
            values["mean"] - values["ci_low"],
            values["ci_high"] - values["mean"]
        ])

    if not names:
        print("Not enough data to plot this metric.")
        return

    errors = np.array(errors).T

    plt.figure(figsize=(9, 5))

    plt.bar(names, means, yerr=errors, capsize=5)

    plt.ylabel(metric)
    plt.title(f"Scenario comparison: {metric}")
    plt.grid(axis="y")
    plt.tight_layout()
    plt.show()
