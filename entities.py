class Car:
    def __init__(self, car_id, num_passengers, arrival, passengers):
        self.car_id=car_id
        self.num_passengers = num_passengers
        self.arrival_time=arrival
        self.parking_time=None
        self.departure_time=None
        self.passengers=passengers

class Visitor:
    def __init__(self, id, car_id):
        self.visitor_id=id
        self.car_id=car_id
        self.ready_to_leave=False
        self.current_location="parking" #can be parking, concourse, food court
        self.eating_time=None

        # Food court timestamps
        self.food_court_queue_enter_time = None
        self.cooking_start_time = None
        self.food_ready_time = None
        self.eating_start_time = None
