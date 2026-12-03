"""Run one replication of the baseline and show its KPIs and plots."""
import random

import performance
import sim
from config import Config


def main(seed=1):
    random.seed(seed)
    config = Config()
    statistics = sim.Simulation(config).run()
    print(performance.collect_kpis(statistics, config))
    performance.plot_run(statistics, config)


if __name__ == "__main__":
    main()
