
class Config:
    # Simulation
    simulation_time = 8 * 60          # arrivals are accepted in [0, simulation_time]
    drain = True                      # after closing, process events until the mall is empty

    # Capacities
    park_capacity = 50
    dining_capacity = 30
    service_capacity = 10

    # Travel times (minutes)
    parking_to_concourse_time = 3
    concourse_to_food_time = 2
    concourse_to_supermarket_time = 2
    concourse_to_specialized_time = 3

    # Activity times (mean and standard deviation)
    mean_cooking_time = 10
    sigma_cooking_time = 2
    mean_eat_time = 20
    sigma_eat_time = 4
    mean_supermarket_time = 20
    sigma_supermarket_time = 8
    mean_specialized_time = 30
    sigma_specialized_time = 10
    time_distribution = "lognormal"   # or "exponential" (sigmas then ignored)

    # Visitor arrivals
    mean_interarrival = 2.5           # off-peak mean time between cars
    # (start minute, multiplier of mean_interarrival)
    arrival_profile = ((0, 1.0), (180, 0.3), (240, 0.6), (360, 1.0))

    # Food court servers
    num_servers = 5

    def __init__(self, **overrides):
        for name, value in overrides.items():
            if not hasattr(type(self), name):
                raise AttributeError(f"unknown parameter: {name}")
            setattr(self, name, value)
