from queue import PriorityQueue
import random
import numpy as np
import math
import places
import entities
import resources
import distributions


class Event:
    def __init__(self, time, event_type, data=None):
        self.time = time
        self.event_type = event_type
        self.data = data


class Simulation:
    def __init__(self, config):
        self.current_time = 0
        self.FES = PriorityQueue()
        self.event_counter = 0

        self.visitors = {}
        self.cars = {}
        self.statistics = {}

        self.parking_lot = resources.Parking_lot(config.park_capacity)
        self.dining_area = resources.DiningArea(config.dining_capacity)
        self.service_area = resources.ServiceArea(config.service_capacity)
        self.concourse = places.Location()
        self.food_court = places.Location()

        self.simulation_time = config.simulation_time
        self.parking_to_concourse_time = config.parking_to_concourse_time
        self.concourse_to_supermarket_time = config.concourse_to_supermarket_time
        self.concourse_to_specialized_time = config.concourse_to_specialized_time
        self.concourse_to_food_time = config.concourse_to_food_time
        self.mean_cooking_time = config.mean_cooking_time
        self.mean_eat_time = config.mean_eat_time
        self.sigma_cooking_time = config.sigma_cooking_time
        self.sigma_eat_time = config.sigma_eat_time
        self.mean_interarrival = config.mean_interarrival
        self.arrival_profile = config.arrival_profile
        self.drain = config.drain
        self.time_distribution = config.time_distribution
        self.mean_supermarket_time = config.mean_supermarket_time
        self.mean_specialized_time = config.mean_specialized_time
        self.sigma_supermarket_time = config.sigma_supermarket_time
        self.sigma_specialized_time = config.sigma_specialized_time

        self.car_id = 0
        self.visitor_id = 0

        self.table_queue = []
        self.parking_queue = []

        # Food Court queues and resources
        self.servers = [
            resources.Server(i, self.mean_cooking_time, self.sigma_cooking_time)
            for i in range(config.num_servers)]

        self.cooking_queue = []
        self.service_queue = []

        self.occupied_counter = 0

        # statistics
        self.kpis = {}
        self.statistics = {
            # Individual measurements
            "parking_wait_time": [],
            "parking_duration": [],
            "food_court_wait_time": [],
            "total_time_in_system": [],
            "table_wait_from_order": [],
            "table_wait_from_ready": [],

            # Queue measurements: lists of (time, value) step-function breakpoints
            "parking_queue_length": [(0, 0)],
            "food_court_queue_length": [(0, 0)],
            "table_queue_length": [(0, 0)],
            "service_queue_length": [(0, 0)],

            # Kitchen servers: cooking / blocked (food ready, no space in service area)
            "server_busy_history": [(0, 0)],
            "server_blocked_history": [(0, 0)],
            "server_occupied_history": [(0, 0)],

            # utilization
            "parking_occupancy_history": [(0, 0)],
            "dining_occupancy_history": [(0, 0)],
            "service_occupancy_history": [(0, 0)],

            # Counters
            "cars_arrived": 0,
            **dict.fromkeys(("visitors_arrived", "cars_served", "visitors_served",
                             "cars_served_by_close", "visitors_served_by_close"), 0),
        }

    def schedule_event(self, time, event_type, data=None):
        event = Event(time, event_type, data)

        # event_counter breaks ties between simultaneous events (first scheduled, first served)
        self.FES.put((time, self.event_counter, event))
        self.event_counter += 1

    # ARRIVAL PROCESS

    def next_arrival_time(self, time):
        """Next car arrival after `now` for a Poisson process whose mean interarrival time is
        mean_interarrival * multiplier, with the multiplier piecewise constant in time
        (arrival_profile).  If the candidate falls beyond the end of the current period, the
        clock is moved to that boundary and the draw is repeated with the new rate; by the
        memoryless property this gives exactly the non-homogeneous Poisson process."""
        while True:
            multiplier = [m for start, m in self.arrival_profile if start <= time][-1]
            boundary = min((start for start, _ in self.arrival_profile if start > time),
                           default=math.inf)
            candidate = time + distributions.generate_interarrival_time(
                self.mean_interarrival * multiplier)
            if candidate <= boundary:
                return candidate
            time = boundary

    def shopping_time(self, mean, sigma):
        if self.time_distribution == "exponential":
            return distributions.generate_exponential(mean)
        return distributions.generate_lognormal(mean, sigma)

    def cooking_and_eating_time(self):
        if self.time_distribution == "exponential":
            return (distributions.generate_exponential(self.mean_cooking_time),
                    distributions.generate_exponential(self.mean_eat_time))
        return distributions.generate_2lognormal(
            self.mean_cooking_time, self.sigma_cooking_time,
            self.mean_eat_time, self.sigma_eat_time)

    def record_servers(self):
        busy = sum(s.status == "busy" for s in self.servers)
        blocked = sum(s.status == "blocked" for s in self.servers)
        for name, count in (("busy", busy), ("blocked", blocked), ("occupied", busy + blocked)):
            self.statistics[f"server_{name}_history"].append((self.current_time, count))

    # CAR ARRIVALS

    def generate_arrivals(self):
        passengers = []
        num_passengers = random.randint(1, 5)
        for _ in range(num_passengers):
            visitor = entities.Visitor(self.visitor_id, self.car_id)
            passengers.append(visitor)
            self.visitors[self.visitor_id] = visitor
            self.visitor_id += 1
        car = entities.Car(self.car_id, num_passengers, self.current_time, passengers)
        self.cars[self.car_id] = car

        self.statistics["cars_arrived"] += 1
        self.statistics["visitors_arrived"] += num_passengers

        # generate next arrival
        next_arrival = self.next_arrival_time(self.current_time)
        if next_arrival <= self.simulation_time:
            self.schedule_event(next_arrival, "CAR_ARRIVAL")

        # try parking current car
        if not self.parking_lot.is_full():
            self.parking_lot.park()
            car.parking_time = self.current_time

            self.statistics["parking_occupancy_history"].append((
                self.current_time, self.parking_lot.occupied_spaces))

            self.schedule_event(self.current_time + self.parking_to_concourse_time,
                                "CAR_REACHES_CONCOURSE", self.car_id)

        else:
            self.parking_queue.append(self.car_id)

            self.statistics["parking_queue_length"].append(
                (self.current_time, len(self.parking_queue)))

        self.car_id += 1

    # VISITOR MOVEMENT

    def handle_concourse_arrival(self, car_id):
        car = self.cars[car_id]

        for visitor in car.passengers:

            choice = random.random()

            if choice < 0.25:
                # Food court
                self.schedule_event(
                    self.current_time + self.concourse_to_food_time,
                    "FOOD_COURT_ARRIVAL",
                    visitor.visitor_id
                )

            elif choice < 0.75:
                # Supermarket
                visit_time = (
                    2 * self.concourse_to_supermarket_time
                    + self.shopping_time(
                        self.mean_supermarket_time, self.sigma_supermarket_time
                    )
                )

                self.schedule_event(
                    self.current_time + visit_time,
                    "STORE_VISIT_COMPLETE",
                    visitor.visitor_id
                )

            else:
                # Specialized stores
                visit_time = (
                    2 * self.concourse_to_specialized_time
                    + self.shopping_time(
                        self.mean_specialized_time, self.sigma_specialized_time
                    )
                )

                self.schedule_event(
                    self.current_time + visit_time,
                    "STORE_VISIT_COMPLETE",
                    visitor.visitor_id
                )

    # FOOD PREP

    def handle_food_court_arrival(self, visitor_id):
        visitor = self.visitors[visitor_id]
        visitor.food_court_queue_enter_time = self.current_time
        self.cooking_queue.append(visitor_id)

        self.statistics["food_court_queue_length"].append(
            (self.current_time, len(self.cooking_queue)))

        self.start_cooking()

    def start_cooking(self):
        for server in self.servers:
            if self.cooking_queue and server.is_available():

                visitor_id = self.cooking_queue.pop(0)
                visitor = self.visitors[visitor_id]
                # kpi collection
                self.statistics["food_court_wait_time"].append(
                    self.current_time - visitor.food_court_queue_enter_time)

                self.statistics["food_court_queue_length"].append(
                    (self.current_time, len(self.cooking_queue)))

                server.start_cooking(visitor)
                self.record_servers()

                cooking_time, eating_time = self.cooking_and_eating_time()
                visitor.eating_time = eating_time
                self.schedule_event(
                    self.current_time + cooking_time,
                    "COOKING_COMPLETE",
                    server.server_id
                )

    def handle_cooking_complete(self, server_id):
        server = self.servers[server_id]
        visitor = server.finish_cooking()

        if visitor is None:
            return

        # the server now holds the finished meal ("blocked") until a service-area space is free
        self.record_servers()
        visitor.food_ready_time = self.current_time
        self.service_queue.append(server_id)

        self.statistics["service_queue_length"].append(
            (self.current_time, len(self.service_queue)))
        self.move_to_service_area()

    def move_to_service_area(self):

        while self.service_queue and not self.service_area.is_full():
            server_id = self.service_queue.pop(0)

            self.statistics["service_queue_length"].append(
                (self.current_time, len(self.service_queue)))

            server = self.servers[server_id]

            visitor = server.release_visitor()
            self.record_servers()

            self.service_area.occupy_space()

            self.statistics["service_occupancy_history"].append(
                (self.current_time, self.service_area.occupied_spaces))

            self.start_eating(visitor)

            # servers can accept another order
            self.start_cooking()

    def start_eating(self, visitor):
        if not self.dining_area.is_full():
            self.seat_visitor(visitor)

            # a service area space is now freed up
            self.move_to_service_area()
        else:
            self.table_queue.append(visitor)
            self.statistics["table_queue_length"].append(
                (self.current_time, len(self.table_queue)))

    def seat_visitor(self, visitor):
        """Visitor leaves the service area and sits at a table (a table must be free)."""
        self.service_area.release_space()
        self.dining_area.seat(visitor, self.current_time)
        visitor.eating_start_time = self.current_time

        self.statistics["table_wait_from_order"].append(
            self.current_time - visitor.food_court_queue_enter_time)

        self.statistics["table_wait_from_ready"].append(
            self.current_time - visitor.food_ready_time)

        self.statistics["service_occupancy_history"].append(
            (self.current_time, self.service_area.occupied_spaces))

        self.statistics["dining_occupancy_history"].append(
            (self.current_time, self.dining_area.occupied_spaces))

        self.schedule_event(self.current_time + visitor.eating_time,
                            "EATING_COMPLETE", visitor.visitor_id)

    def handle_eating_complete(self, visitor_id):
        visitor = self.visitors[visitor_id]

        self.dining_area.release_space(visitor, self.current_time)
        self.statistics["dining_occupancy_history"].append(
            (self.current_time, self.dining_area.occupied_spaces))
        # passenger is ready to leave, walks to the parking
        self.schedule_event(
            self.current_time + self.concourse_to_food_time
            + self.parking_to_concourse_time,
            "VISITOR_READY_TO_LEAVE",
            visitor.visitor_id)

        self.seat_waiting_customer()

    def seat_waiting_customer(self):
        while self.table_queue and not self.dining_area.is_full():

            visitor = self.table_queue.pop(0)

            self.statistics["table_queue_length"].append(
                (self.current_time, len(self.table_queue)))

            self.seat_visitor(visitor)

        # a server is unblocked because of a freed up service space
        self.move_to_service_area()

    def handle_store_visit_complete(self, visitor_id):
        self.schedule_event(
            self.current_time + self.parking_to_concourse_time,
            "VISITOR_READY_TO_LEAVE",
            visitor_id)

    def check_car_departure(self, visitor):
        visitor.ready_to_leave = True
        car = self.cars[visitor.car_id]

        if all(p.ready_to_leave for p in car.passengers):
            self.schedule_event(self.current_time, "CAR_DEPARTURE", car.car_id)

    def handle_car_departure(self, car_id):
        car = self.cars[car_id]

        car.departure_time = self.current_time
        self.statistics["parking_wait_time"].append(car.parking_time - car.arrival_time)
        self.statistics["parking_duration"].append(car.departure_time - car.parking_time)
        self.statistics["total_time_in_system"].append(car.departure_time - car.arrival_time)
        self.statistics["cars_served"] += 1
        self.statistics["visitors_served"] += len(car.passengers)
        if self.current_time <= self.simulation_time:
            self.statistics["cars_served_by_close"] += 1
            self.statistics["visitors_served_by_close"] += len(car.passengers)

        self.parking_lot.release_space()

        self.statistics["parking_occupancy_history"].append(
            (self.current_time, self.parking_lot.occupied_spaces))

        # the freed space goes to the car that has waited longest
        if self.parking_queue:
            next_car_id = self.parking_queue.pop(0)

            self.statistics["parking_queue_length"].append(
                (self.current_time, len(self.parking_queue)))

            next_car = self.cars[next_car_id]
            self.parking_lot.park()
            next_car.parking_time = self.current_time
            self.statistics["parking_occupancy_history"].append(
                (self.current_time, self.parking_lot.occupied_spaces))

            self.schedule_event(self.current_time + self.parking_to_concourse_time,
                                "CAR_REACHES_CONCOURSE",
                                next_car_id)

    def run(self):

        self.schedule_event(0, "CAR_ARRIVAL")

        while not self.FES.empty():
            _, _, event = self.FES.get()

            # drain=True: arrivals stop at closing time but everybody inside is processed
            if not self.drain and event.time > self.simulation_time:
                break

            self.current_time = event.time

            if event.event_type == "CAR_ARRIVAL":
                self.generate_arrivals()

            elif event.event_type == "CAR_REACHES_CONCOURSE":
                self.handle_concourse_arrival(event.data)

            elif event.event_type == "STORE_VISIT_COMPLETE":
                self.handle_store_visit_complete(event.data)

            elif event.event_type == "FOOD_COURT_ARRIVAL":
                self.handle_food_court_arrival(event.data)

            elif event.event_type == "COOKING_COMPLETE":
                self.handle_cooking_complete(event.data)

            elif event.event_type == "EATING_COMPLETE":
                self.handle_eating_complete(event.data)

            elif event.event_type == "VISITOR_READY_TO_LEAVE":
                self.check_car_departure(self.visitors[event.data])

            elif event.event_type == "CAR_DEPARTURE":
                self.handle_car_departure(event.data)
        return self.statistics
