import main
import numpy as np
import math 
import matplotlib.pyplot as plt


def collect_kpis(statistics):
        results = {}

        # utilization
        utilization_kpis=[
            "parking_occupancy_history",
            "dining_occupancy_history"
        ]


        data = np.array(statistics["parking_occupancy_history"])
        times=data[:,0]
        occupancy=data[:,1]
        utilization=occupancy/main.Config.park_capacity
        dt = np.diff(times)
        occupied_time = np.cumsum(occupancy[:-1] * dt)
        cumulative_utilization = (occupied_time / (main.Config.park_capacity * times[1:]))
        results["parking_utilization"]=list(zip(times,utilization,cumulative_utilization))


        data = np.array(statistics["dining_occupancy_history"])
        times=data[:,0]
        occupancy=data[:,1]
        utilization=occupancy/main.Config.park_capacity
        dt = np.diff(times)
        occupied_time = np.cumsum(occupancy[:-1] * dt)
        cumulative_utilization = (occupied_time / (main.Config.park_capacity * times[1:]))
        results["dining_utilization"]=list(zip(times,utilization,cumulative_utilization))
                                  

        # Time-based KPIs
        time_kpis = [
            "parking_wait_time",
            "parking_duration",
            "total_time_in_system",
            "food_court_wait_time",
            "table_wait_from_order",
            "table_wait_from_ready"
        ]

        for kpi in time_kpis:
            values = statistics[kpi]

            if values:
                results[kpi] = {
                    "mean": np.mean(values),
                    "median": np.median(values),
                    "p95": np.percentile(values, 95)
                }

        # Queue KPIs
        queue_kpis = [
            "parking_queue_length",
            "food_court_queue_length",
        ]

        for kpi in queue_kpis:
            values = statistics[kpi]

            if values:
                results[kpi] = {
                    "maximum": max(values)
                }

        # Throughput
        results["cars_served"] = statistics["cars_served"]

        results["visitors_served"] = statistics["visitors_served"]

        results["cars_per_hour"] = (
            statistics["cars_served"] / main.Config.simulation_time * 60
        )

        results["visitors_per_hour"] = (
            statistics["visitors_served"] / main.Config.simulation_time * 60
        )

        return results

def plot_utilization(data):

    times, utilization, cumulative = map(np.array, zip(*data))
    plt.step(times, utilization * 100, where="post",
            label="Instantaneous")

    plt.plot(times, cumulative * 100,
            label="Cumulative average")

    plt.xlabel("Time")
    plt.ylabel("Utilization (%)")
    plt.legend()
    plt.grid()
    plt.show()