from queue import PriorityQueue
import random
import numpy as np
import math
import places
import entities
import resources
import distributions
import sim
import performance
from config import Config

class Config:
    # Simulation
    simulation_time = 8 * 60

    # Capacities
    park_capacity = 50
    dining_capacity = 30
    service_capacity = 10

    # Travel times (minutes)
    parking_to_concourse_time = 3
    concourse_to_food_time = 2
    concourse_to_supermarket_time = 2
    concourse_to_specialized_time = 3

    # Cooking and eating times (mean and standard deviation)
    mean_cooking_time = 10
    sigma_cooking_time = 2

    mean_eat_time = 20
    sigma_eat_time = 4

    mean_supermarket_time = 20
    sigma_supermarket_time=8
    mean_specialized_time = 30
    sigma_specialized_time=10

    # Visitor arrivals
    mean_interarrival = 2.5

    #service area
    num_servers=5

def main():    
    config=Config()

    my_sim=sim.Simulation(config)

    statistics=my_sim.run()

    results=performance.collect_kpis(statistics, config)
    performance.plot_run(statistics, config)

    print(results)

if __name__=="__main__":
    main()