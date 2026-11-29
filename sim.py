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
        self.event_type=event_type
        self.data=data

class Simulation:
    def __init__(self,config):
        self.current_time=0
        self.FES=PriorityQueue()
        self.event_counter=0

        self.visitors={}
        self.cars={}
        self.statistics={}
        
        self.parking_lot=resources.Parking_lot(config.park_capacity)
        self.dining_area=resources.DiningArea(config.dining_capacity)
        self.service_area = resources.ServiceArea(config.service_capacity)
        self.concourse=places.Location()
        self.food_court=places.Location()

        self.simulation_time=config.simulation_time
        self.parking_to_concourse_time=config.parking_to_concourse_time
        self.concourse_to_food_time=config.concourse_to_food_time
        self.mean_cooking_time=config.mean_cooking_time
        self.mean_eat_time=config.mean_eat_time
        self.sigma_cooking_time=config.sigma_cooking_time
        self.sigma_eat_time=config.sigma_eat_time
        self.mean_interarrival=config.mean_interarrival

        self.car_id=0
        self.visitor_id=0

        self.table_queue = []
        self.parking_queue=[]

        # Food Court queues and resources

        self.servers = [
    resources.Server(i, self.mean_cooking_time, self.sigma_cooking_time)
    for i in range(config.num_servers)]
        
        self.cooking_queue = []
        self.service_queue = []

        self.occupied_counter = 0

        #statistics
        self.kpis={}
        self.statistics = {
        # Individual measurements
        "parking_wait_time": [],
        "parking_duration": [],
        "food_court_wait_time": [],
        "total_time_in_system": [],
        "table_wait_from_order": [],
        "table_wait_from_ready": [],

        # Queue measurements
        "parking_queue_length": [],
        "food_court_queue_length": [],

        # Resource occupancy
        "parking_occupancy": [],
        "dining_occupancy": [],
        "service_occupancy": [],

        # Counters
        "cars_served": 0,
        "visitors_served": 0
    }

    def schedule_event(self, time, event_type, data=None):
        event=Event(time,event_type,data)

        self.FES.put((time, self.event_counter, event))
        self.event_counter+=1

    #CAR ARRIVALS

    def generate_arrivals(self):
        passengers=[]
        num_passengers=random.randint(1,5)
        for _ in range(num_passengers):
            visitor = entities.Visitor(self.visitor_id, self.car_id)
            passengers.append(visitor)
            self.visitors[self.visitor_id]=visitor
            self.visitor_id+=1
        car=entities.Car(self.car_id, num_passengers, self.current_time, passengers)
        self.cars[self.car_id]=car

        #generate next arrival
        next_arrival = self.current_time+distributions.generate_interarrival_time(self.mean_interarrival)
        if next_arrival<=self.simulation_time:
            self.schedule_event(next_arrival, "CAR_ARRIVAL")


        #try parking current car
        if not self.parking_lot.is_full():
            self.parking_lot.park()
            car.parking_time=self.current_time
            
            self.statistics["parking_occupancy"].append(
            self.parking_lot.occupied_spaces)

            self.schedule_event(self.current_time+self.parking_to_concourse_time, "CAR_REACHES_CONCOURSE", self.car_id)
        
        else:
            self.parking_queue.append(self.car_id)

            self.statistics["parking_queue_length"].append(len(self.parking_queue))
        
        self.car_id+=1


    #VISITOR MOVEMENT
    def handle_concourse_arrival(self, car_id):
        car=self.cars[car_id]

        for visitor in car.passengers:
            if random.random()<0.7: #temporary until other places logic written
                self.schedule_event(self.current_time+self.concourse_to_food_time, "FOOD_COURT_ARRIVAL", visitor.visitor_id)
            else:
                self.check_car_departure(visitor)

    #FOOD PREP
    def handle_food_court_arrival(self, visitor_id):
        visitor = self.visitors[visitor_id]
        visitor.food_court_queue_enter_time=self.current_time
        self.cooking_queue.append(visitor_id)

        self.statistics["food_court_queue_length"].append(
        len(self.cooking_queue))

        self.start_cooking()

    def start_cooking(self):
        for server in self.servers:
            if self.cooking_queue and server.is_available():

                visitor_id = self.cooking_queue.pop(0)
                visitor = self.visitors[visitor_id]
                #kpi collection
                self.statistics["food_court_wait_time"].append(
                self.current_time - visitor.food_court_queue_enter_time)

                self.statistics["food_court_queue_length"].append(
                len(self.cooking_queue))

                server.start_cooking(visitor)

                cooking_time, eating_time = distributions.generate_cooking_and_eating_time(self.mean_cooking_time,self.sigma_cooking_time,self.mean_eat_time,self.sigma_eat_time)
                visitor.eating_time=eating_time
                self.schedule_event(
                    self.current_time + cooking_time,
                    "COOKING_COMPLETE",
                    server.server_id
                )

    def handle_cooking_complete(self, server_id):
        server=self.servers[server_id]
        visitor = server.finish_cooking()

        if visitor is None:
            return

        visitor.food_ready_time = self.current_time
        self.service_queue.append(server_id)
        self.move_to_service_area()

    def move_to_service_area(self):

        while self.service_queue and not self.dining_area.is_full():
            server_id = self.service_queue.pop(0)
            server = self.servers[server_id]

            visitor = server.release_visitor()

            self.service_area.occupy_space()

            self.statistics["service_occupancy"].append(
            self.service_area.occupied_spaces)

            self.start_eating(visitor)

            #servers can accept another order
            self.start_cooking()


    def start_eating(self, visitor):
        if not self.dining_area.is_full():
            self.service_area.release_space()
            self.dining_area.seat(visitor,self.current_time)

            self.statistics["table_wait_from_order"].append(
            self.current_time - visitor.food_court_queue_enter_time)

            self.statistics["table_wait_from_ready"].append(
            self.current_time - visitor.food_ready_time)

            self.statistics["service_occupancy"].append(
            self.service_area.occupied_spaces)

            self.statistics["dining_occupancy"].append(
            self.dining_area.occupied_spaces)

            self.schedule_event(self.current_time+visitor.eating_time, "EATING_COMPLETE", visitor.visitor_id)

            #a service area space is now freed up
            self.move_to_service_area()
        else:
            self.table_queue.append(visitor)

    def handle_eating_complete(self, visitor_id):
        visitor=self.visitors[visitor_id]

        self.dining_area.release_space(visitor, self.current_time)
        self.statistics["dining_occupancy"].append(
        self.dining_area.occupied_spaces)
        #passenger is ready to leave, check wheter their whole group is
        self.check_car_departure(visitor)
        self.seat_waiting_customer()

    def seat_waiting_customer(self):
        while self.table_queue and not self.dining_area.is_full():

            visitor=self.table_queue.pop(0)
            self.dining_area.seat(visitor,self.current_time)
            eating_time=visitor.eating_time

            self.schedule_event( self.current_time + eating_time,"EATING_COMPLETE",visitor.visitor_id)

        # a server is unblocked because of a freed up service space
        self.move_to_service_area()

    def check_car_departure(self, visitor):
        visitor.ready_to_leave = True
        car=self.cars[visitor.car_id]

        if all(p.ready_to_leave for p in car.passengers):
            self.schedule_event(self.current_time, "CAR_DEPARTURE", car.car_id)


    def handle_car_departure(self,car_id):
        car=self.cars[car_id]

        car.departure_time=self.current_time
        self.statistics["parking_wait_time"].append(car.parking_time-car.arrival_time)
        self.statistics["parking_duration"].append(car.departure_time-car.parking_time)
        self.statistics["total_time_in_system"].append(car.departure_time-car.arrival_time)
        self.statistics["cars_served"] += 1
        self.statistics["visitors_served"] += len(car.passengers)

        self.parking_lot.release_space()
        
        self.statistics["parking_occupancy"].append(
        self.parking_lot.occupied_spaces)

        if self.parking_queue:
            next_car_id=self.parking_queue.pop(0)

            self.statistics["parking_queue_length"].append(
            len(self.parking_queue))

            next_car=self.cars[next_car_id]
            self.parking_lot.park()
            next_car.parking_time=self.current_time

            self.schedule_event(self.current_time+self.parking_to_concourse_time,
                                "CAR_REACHES_CONCOURSE",
                                next_car_id)            

    def run(self):

        self.schedule_event(0, "CAR_ARRIVAL")

        while not self.FES.empty():
            _ , _ , event=self.FES.get()

            if event.time>self.simulation_time:
                break

            self.current_time = event.time

            if event.event_type=="CAR_ARRIVAL":
                self.generate_arrivals()
            
            elif event.event_type=="CAR_REACHES_CONCOURSE":
                self.handle_concourse_arrival(event.data)
            
            elif event.event_type == "FOOD_COURT_ARRIVAL":
                self.handle_food_court_arrival(event.data)

            elif event.event_type == "COOKING_COMPLETE":
                self.handle_cooking_complete(event.data)

            elif event.event_type == "EATING_COMPLETE":
                self.handle_eating_complete(event.data)
            
            elif event.event_type == "CAR_DEPARTURE":
                self.handle_car_departure(event.data)
        self.kpis=self.collect_kpis()

    def collect_kpis(self):
        results = {}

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
            values = self.statistics[kpi]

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
            values = self.statistics[kpi]

            if values:
                results[kpi] = {
                    "maximum": max(values)
                }

        # Throughput
        results["cars_served"] = self.statistics["cars_served"]

        results["visitors_served"] = self.visitor_id

        results["cars_per_hour"] = (
            self.statistics["cars_served"] / self.simulation_time * 60
        )

        results["visitors_per_hour"] = (
            self.statistics["visitors_served"] / self.simulation_time * 60
        )

        return results
