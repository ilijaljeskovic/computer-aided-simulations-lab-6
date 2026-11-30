import main
import numpy as np
import math 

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
        results["parking_utilization"]=list(zip(times,utilization))

        data = np.array(statistics["dining_occupancy_history"])
        times=data[:,0]
        occupancy=data[:,1]
        utilization=occupancy/main.Config.park_capacity
        results["dining_utilization"]=list(zip(times,utilization))
                                  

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

        results["visitors_served"] = visitor_id

        results["cars_per_hour"] = (
            statistics["cars_served"] / main.Config.simulation_time * 60
        )

        results["visitors_per_hour"] = (
            statistics["visitors_served"] / main.Config.simulation_time * 60
        )

        return results
