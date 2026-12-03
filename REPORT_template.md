---
title: "Dynamics in a Commercial and Entertainment Complex — a discrete-event simulation study"
---

# 1. Summary

A discrete-event simulator of the mall was built, verified against analytic results, and used to run a small, deliberately chosen set of experiments: 8 experiments, 36 distinct parameter sets, 200 independent simulated days each. All results are means over the 200 days with a 95 % Student-t confidence interval (written *mean ± half-width*); comparisons between scenarios use the same random seeds, so differences have their own paired confidence intervals.

1. **In the baseline the kitchen is the bottleneck.** Five servers with a 10-minute cooking time can deliver 0.5 meals/min while the peak asks for up to 1/min. Visitors wait 28.8 ± 1.5 min to be cooked for. The parking lot is full 26.5 % of the time and the 30 tables are never full.
2. **Bottlenecks move; they are not removed.** Enlarging the parking lot from 30 to 80 spaces removes the parking wait (30.3 → 0 min) but the kitchen wait grows (7.3 → 33.1 min). The mean stay improves far less than the parking wait suggests, and throughput hardly changes.
3. **Blocking propagates backwards only when capacities are unbalanced.** With 5 servers the tables are irrelevant down to 10 tables. With 10 servers, 10 tables leave 2.12 ± 0.10 servers blocked on average and cancel the whole benefit of the faster kitchen; 20 tables give a stay of 43.8 ± 0.2 min instead of 61.5 ± 1.4. Longer meals push the effect all the way back to the parking lot (§6.5).
4. **Non-stationary arrivals matter more than distributional assumptions.** A constant arrival rate with the same daily number of cars removes parking saturation altogether (27 % → 0 % of the time) and shortens the mean stay from 61.5 to 45.5 min. This is the main reason a stationary Markov model cannot describe the system (§7).

# 2. System abstraction

![Logical schema of the system. Solid arrows are the paths of the moving entities; dotted arrows are the blocking back-pressure.](figures/fig0_schema.png){width=62%}

**Moving entities.** *Cars* arrive with 1–5 passengers (uniform) and are the unit that occupies a parking space; *visitors* (the passengers) make their own choices. A car leaves only when all its passengers have returned, so the stay of a car is the maximum over its passengers.

**Transit points and paths.** Every visitor walks from the lot to the concourse (3 min) and then chooses independently: supermarket (50 %, log-normal visit, mean 20 min, sd 8), specialty shops (25 %, mean 30, sd 10) or food court (25 %). In the food court the visitor queues (FIFO), is cooked for by one of the servers (log-normal, mean 10, sd 2), moves to the service area, takes a table (eats for a log-normal time, mean 20, sd 4) and walks back to the car.

**Capacity constraints.** Parking lot 50 cars (excess cars wait in a FIFO queue outside, no abandonment); 5 kitchen servers; service area 10 places; 30 tables. The blocking chain of the assignment is explicit: when all tables are taken, finished visitors stay in the service area; when the service area is full, a server that has finished a meal cannot hand it over and stays **blocked**, so it cannot cook; the cooking queue then grows, stays get longer and the parking lot stays full for longer.

**Time-varying input.** Cars arrive as a non-homogeneous Poisson process with a mean gap of 2.5 min, multiplied by 0.3 during hours 3–4 (peak), 0.6 during hours 4–6 and 1.0 otherwise. The mall is open for 8 hours (480 min); arrivals stop at closing and everyone inside is allowed to finish and leave.

# 3. The simulator

| File | Contents |
|---|---|
| `config.py` | all parameters; `Config(num_servers=8)` overrides any of them |
| `sim.py` | `Event` and `Simulation`: future-event set, event handlers, statistics |
| `entities.py`, `resources.py`, `places.py` | `Car`, `Visitor`; parking lot, service area, dining area, `Server` (idle → busy → blocked → idle) |
| `distributions.py` | log-normal samplers parametrised by the actual mean and standard deviation; exponential gaps |
| `performance.py` | KPI computation, time-weighted averages, confidence intervals |
| `validate.py`, `experiments.py`, `analysis.py`, `main.py` | verification tests; the experiments; figures and tables; a single run |

**Future-event set.** `Simulation.FES` is a `queue.PriorityQueue` of tuples `(time, counter, Event)`. The counter, incremented at every scheduling call, breaks ties between simultaneous events (first scheduled, first served). The main loop pops the earliest event, advances the clock and dispatches on its type: `CAR_ARRIVAL`, `CAR_REACHES_CONCOURSE`, `STORE_VISIT_COMPLETE`, `FOOD_COURT_ARRIVAL`, `COOKING_COMPLETE`, `EATING_COMPLETE`, `VISITOR_READY_TO_LEAVE`, `CAR_DEPARTURE`. Only handlers change the state, and each may schedule new events.

**State.** Dictionaries hold the cars and visitors; Python lists are the FIFO queues (parking, cooking, service-area hand-over, tables); counters represent parking, service area and tables; each `Server` holds its status and the visitor it is serving. Passengers are linked to their car, which is how group departure is enforced.

**Non-homogeneous arrivals.** A gap is drawn at the rate in force; if it ends beyond the next change of the profile, the clock moves to that change and the gap is redrawn at the new rate. By memorylessness this is exactly a piecewise-constant Poisson process.

**Statistics.** Every state variable that changes with time (parking occupancy, the four queue lengths, service-area and table occupancy, servers busy/blocked) is stored as a list of `(time, value)` breakpoints; waiting times are stored per car or visitor. Time averages are exact integrals of those step functions over the 480 opening minutes, and the *saturation probability* is the share of time the occupancy equals the capacity.

**Replications and confidence intervals.** One day is a *terminating* simulation (empty at opening, arrivals stop at closing), so replications are independent days. Replication *r* of every scenario uses `random.seed(10000 + r)`. For each metric the 200 values give a mean and a 95 % Student-t interval; paired differences use the same seeds.

**KPIs.** Time in the mall (mean, median, 95th percentile); waits for parking, for a cook and for a table; occupancy, utilisation and saturation probability of parking, tables, service area and servers; average and maximum length of each queue; blocked servers; visitors served per hour. The tables below report the ones that explain the experiments.

**Verification** (`python validate.py`, `results/validation.txt`; all checks pass): state invariants after every event in five stress configurations (about 580,000 checks: occupancy within capacity, service-area occupancy equals the table queue, blocked servers equal the hand-over queue, no idle server with waiting customers, no free table with a table queue); equality of the time-averaged and the per-entity measures (relative difference < 3 × 10⁻¹⁵); an M/M/5 kitchen against the Erlang-C formula (simulated mean wait 5.83 ± 0.30 min, theory 5.54); a heavily loaded system with 4 tables, whose throughput must equal tables / mean eating time (0.2003 ± 0.0003 against 0.2000 meals/min); the log-normal sampler (mean 19.996 for target 20, sd 7.984 for 8); arrivals per period against their expectation; identical results for identical seeds.

# 4. Which scenarios, and why

The baseline shows (§6.1) that only the kitchen and the parking lot ever limit the system. The scenarios were chosen to answer the questions that follow, in order, instead of sweeping every parameter: the full sweep of 116 scenarios is deliberately left out.

| Experiment | Scenarios | Question it answers |
|---|---|---|
| Baseline | the supplied parameters | where is the bottleneck, and when? |
| Demand | mean gap between cars 3.5, 2.5, 2.0, 1.5 min | how much extra traffic can the mall take; how non-linear is the response? |
| Parking | 30, 50, 80 spaces | if the lot is the visible problem, does enlarging it help, or does the bottleneck move? |
| Kitchen × tables | 5 or 10 servers × 10, 20, 30 tables | the assignment's blocking mechanism cannot appear unless the kitchen is faster than the tables: when does it? |
| Service area | 1, 10, 30 places (10 servers, 15 tables) | is the buffer between tables and servers worth building? |
| Eating time | 20, 30, 40 min (10 servers, 20 tables) | how far back does a table shortage propagate? |
| Markov | exponential times; constant arrival rate; both | which idealisation needed for a CTMC distorts the results most? |
| Screening | every capacity and time parameter −20 % / +20 % | which inputs matter at all? |

The experiments on service area and eating time use 10 servers on purpose: with the baseline 5 servers the dining side never binds, so its parameters would show nothing.

# 5. Baseline

{{tables/baseline}}

![Baseline day](figures/fig1_baseline_day.png)

Until hour 3 the system is comfortable (about 15 cars parked, 3 of 5 servers busy). The peak multiplies the arrival rate by 3.3: the lot fills within about 45 minutes and is full in 93 % of the days at hour 4, and the kitchen jumps to full utilisation (all five servers cooking 99.5 % of the time between hours 4 and 6) and builds a queue that averages 24.5 ± 1.0 people in that interval (maximum 33.3 ± 1.2). Offered load explains it: 0.4 cars/min × 3 passengers × 25 % = 0.3 visitors/min off-peak against a capacity of 5/10 = 0.5 (ρ = 0.6), but 1.0 visitors/min at the peak (ρ = 2). What keeps the kitchen from collapsing is that the full lot throttles the cars. The dining area is never a problem: about 10 tables are occupied in the busy hours (13.7 ± 0.1 at most), because the kitchen releases only 0.5 meals/min and each stays 20 min (0.5 × 20 = 10).

# 6. Results

Tables show mean ± half-width of the 95 % interval over 200 replications. "P(lot full)" and "P(tables full)" are the shares of the opening time at capacity.

## 6.1 Demand

{{tables/demand}}

The response to load is strongly non-linear. A 25 % increase in traffic (gap 2.0) raises the mean stay by 44 % (61.5 → 88.7 min), the 95th percentile from 109 to 164 min and the mean wait for a space from 4.6 to 26.3 min, but throughput only grows 11 % (93.6 → 103.7 visitors/h) because cars queue outside. With 67 % more traffic the parking queue reaches 124.5 ± 3.2 cars, the stay is 143.7 ± 2.6 min and throughput is 112 visitors/h. At the other end, a quiet day (gap 3.5) has no parking problem at all and a stay of 47 min, close to the pure shopping time. The tables are never full in any of these: **extra traffic alone does not make the food court's dining area a problem; the kitchen saturates first**.

## 6.2 The parking lot moves the bottleneck

{{tables/parking}}

![Parking lot size](figures/fig2_parking.png)

Cutting the lot to 30 spaces makes the parking queue the main source of delay (30.3 ± 1.4 min) and protects the kitchen (7.3 ± 0.4 min). Enlarging it to 80 removes the parking wait entirely and delivers every car to the kitchen, whose wait grows to 33.1 ± 1.7 min. The net gain of 80 over 50 spaces is only 2.4 min in the mean stay (paired difference −2.40, 95 % CI [−3.67, −1.13]) and 0.8 visitors/h of throughput. The waiting does not disappear; it is transferred from the parking queue to the kitchen queue, because the kitchen sets the throughput. A manager looking only at the car park would be tempted to invest in spaces and gain very little.

## 6.3 Kitchen speed × number of tables

{{tables/kitchen_tables}}

![Kitchen speed and tables](figures/fig3_kitchen_tables.png)

With 5 servers the tables matter only at the edge. Ten tables are full half the time (0.50 ± 0.01) but nobody is blocked and the stay is statistically unchanged (+0.96 min, paired CI [−0.17, +2.08]): at most 0.5 meals/min × 20 min = 10 tables are needed. A faster kitchen changes everything, but only together with enough tables. With 10 servers and 20 tables the stay falls to 43.8 ± 0.2 min (−17.7 min against the baseline, paired CI [−19.1, −16.2]), the wait for a cook to 0.8 min and throughput rises to 98.4 visitors/h. With 10 servers and **10 tables** the assignment's blocking appears: tables are full 61 % of the time, 2.12 ± 0.10 of the 10 servers are blocked on average holding a finished meal, and the stay is 60.7 ± 1.3 min, indistinguishable from the baseline (paired CI of the difference [−2.5, +0.9]). The faster kitchen buys nothing: its output is stuck behind the table shortage. The tight dining area is the binding resource; capacity must be added in balance.

## 6.4 The service area: a buffer that relocates the wait

{{tables/service_area}}

With 10 servers and 15 tables a small service area leaves servers blocked (0.46 ± 0.04 with a single place, 0.10 ± 0.02 with 10, none with 30) and lengthens the wait for a cook (2.5 → 1.0 → 0.8 min). But the wait moves to the other side of the buffer: the wait for a table, counted from the moment the food is ready, rises from 1.47 [1.37, 1.57] to 3.06 [2.75, 3.36] and 3.26 [2.90, 3.62] min. The share of time the tables are full (0.23–0.24), the time in the mall (45.5–45.6 min) and throughput do not change; the paired difference of the stay between 1 and 10 places is 0.00 min with CI [−0.34, +0.34]. The service area reallocates waiting between the counter and the table queue; it does not create table capacity.

## 6.5 Eating time: how far back the table shortage travels

{{tables/eating_time}}

![Service area and eating time](figures/fig4_service_area_eating.png)

Lengthening the meal from 20 to 40 minutes (10 servers, 20 tables) shows the whole chain of §2. At 30 min the tables are full 29 % of the time and 0.24 ± 0.04 servers are blocked; at 40 min tables are full 56 % of the time, 1.83 ± 0.09 servers are blocked, the table queue averages 4.9 people, the wait for a cook goes from 0.8 to 4.8 min, stays lengthen from 43.8 to 71.7 min (95th percentile 61 → 125) and the parking lot, which was full 8 % of the time, is now full 36 % of the time with a parking wait of 8.3 min. **The saturation of the tables is felt in the parking lot.** The response is flat and then steep (+8.4 min for the first 10 minutes of eating time, +19.5 for the next ten), the typical signature of a capacity limit being reached.

## 6.6 Sensitivity ranking

{{tables/screening}}

![Sensitivity](figures/fig6_screening.png)

Each input is moved by −20 % and +20 % on its own (differences are paired against the baseline; "n.s." marks intervals that include 0). For the mean stay the ranking is: arrival gap (+27.2 min for 20 % more traffic, −9.7 for 20 % less), number of servers (+21.5 / −9.4), cooking time (−12.5 / +15.5), then parking spaces (+2.4 / −1.7) and eating time (−2.2 / +1.8). The parking lot matters little for the stay but a great deal for the share of time the lot is full (+0.16 / −0.18, comparable to the kitchen servers: +0.17 / −0.09), which is the only dimension on which it ranks high. **Tables and service-area size have exactly zero effect at the baseline**: they never bind, and with identical random numbers the sample paths coincide. The asymmetry (reducing capacity hurts more than increasing it helps) is the mark of a system close to saturation.

# 7. Markovianity and the need for simulation

**When the system reduces to a CTMC.** The state must be a finite vector that, together with exponential clocks, determines the whole future. This holds under extreme idealisation: (i) car arrivals are a *stationary* Poisson process; (ii) every duration (shopping, cooking, eating, walking) is exponential, or phase-type with the phase added to the state, so the remaining time depends only on the current state; (iii) routing is an independent choice with fixed probabilities and no memory of the past; (iv) transfers are instantaneous or exponential; (v) queue disciplines depend only on the state (counts suffice for identical customers); (vi) passengers of a car behave as independent customers. The state is then the number of customers in each stage, the number of blocked servers and the occupancy of service area and tables. Under these hypotheses **finite capacity and blocking do not by themselves break the Markov property**: a network with finite buffers and blocking is still a CTMC, with a large state space and no product-form solution, so it needs numerical solution of the balance equations rather than a closed formula. What blocking invalidates is the classical closed-form theory (Erlang formulas, Jackson networks), not Markovianity as such.

**What breaks it in this system.**

* *Non-exponential durations.* Log-normal times with coefficients of variation of 0.2–0.4 are far from memoryless: the residual time depends on the elapsed time, which the state does not contain.
* *Non-stationary arrivals.* The mall never reaches equilibrium: the peak lasts one hour and the lot needs about 45 minutes to fill. A piecewise-constant profile could be handled as a sequence of transient CTMCs, but each regime is too short for equilibrium and the state must be carried across the changes.
* *Group departure.* A car leaves when the slowest of its passengers is ready: its residual time is the maximum of several residual times, so the state would have to record how many passengers of each car are still inside and where. Parking occupancy is not a function of the number of visitors alone.
* *History dependence.* The cooking and eating times of a visitor are determined when cooking starts, and any dependence of the duration on the visitor's history (group size, time already spent, previous waits) is non-Markovian by construction. FIFO queues with heterogeneous customers need the full order in the state.

**What the experiments show.** The *Markov* experiment relaxes the first two points in the simulator:

{{tables/markov}}

![Markov assumptions](figures/fig5_markov.png)

Replacing the log-normal durations by exponential ones with the same means overstates congestion: mean stay 72.8 ± 1.7 against 61.5 ± 1.4 min, 95th percentile 139 against 109 min, parking lot full 36 % against 27 % of the time. The larger variance (CV 1 instead of 0.2–0.4) lengthens stays and keeps the lot full longer. Replacing the arrival profile by a constant rate with the same expected number of cars per day is much more serious: the lot is **never** saturated (0.00 against 0.27), the kitchen wait is 7.0 instead of 28.8 min, and the mean stay is 45.5 ± 0.3 instead of 61.5 min. A stationary analysis based on average load would therefore miss the main phenomenon of the system, the saturation at the peak. Applying both simplifications gives a mean stay of 56.7 ± 0.5 min, 8 % below the true one, with a 95th percentile that is almost right (112.6 against 109.2 min) by coincidence and a parking saturation that has vanished (0.01 against 0.27): the two errors act in opposite directions and partly cancel in the mean, which is a false reassurance. The assumptions required for an analytic treatment fail precisely for the quantities of interest — the tails of the stay, the transient saturation of the lot, and the interaction of blocking with group departures — which justifies the simulation approach.

# 8. Limitations

* There is no customer abandonment: the parking queue is unbounded (up to 124 cars on the busiest scenario), so the heaviest-load results are pessimistic.
* The parameter values (capacities, times, the 25/50/25 split, 1–5 passengers) are those of the assignment and are not calibrated on data. The qualitative conclusions — bottleneck migration, the need for balanced capacities, the weight of non-stationarity — are what the study supports, not the exact numbers.
* Blocking is modelled at one point (servers holding a finished meal when the service area is full); there is no payment gate at the exit and no visitor takes a second activity.
* Scenarios share seeds but not synchronised random streams, so paired comparisons reduce variance only partly. No correction is applied for the number of intervals reported.

# 9. Reproducing everything

```
pip install -r requirements.txt     # numpy, scipy, matplotlib, pandas
python validate.py                  # verification tests          (~30 s)  -> results/validation.txt
python experiments.py --reps 200    # all scenarios               (~1 min) -> results/*.csv
python analysis.py                  # figures and tables          -> figures/, results/tables/
python build_report.py              # assembles REPORT.md from REPORT_template.md
python main.py                      # a single day with plots (needs a display)
```

Everything is deterministic: replication *r* of each scenario uses seed 10000 + *r*. Output: `results/scenarios.csv` (parameters changed in each scenario), `results/replications.csv` (every replication, every metric), `results/summary.csv` (mean and 95 % interval), `results/differences.csv` (paired differences against each experiment's reference), `results/timeseries.csv` (the baseline day minute by minute), `results/tables/*.md` (the tables of this report).
