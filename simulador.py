import random
import heapq

class Event:
    def __init__(self, time, type):
        self.time = time
        self.type = type  # "chegada" ou "saida"

    def __lt__(self, other):
        return self.time < other.time

def uniforme(a, b):
    return a + (b - a) * random.random()

def simulate(minArrival, maxArrival, minService, maxService, servers, capacity, n_random):
    clock = 0.0
    queue = 0
    in_service = 0
    total_customers = 0
    losses = 0

    state_time = [0.0 for _ in range(capacity + 1)]
    last_event_time = 0.0

    events = []
    heapq.heappush(events, Event(2.0, "arrival"))  
    rng_used = 0

    while rng_used < n_random and events:
        event = heapq.heappop(events)
        clock = event.time

        state = in_service + queue
        state_time[state] += clock - last_event_time
        last_event_time = clock

        if event.type == "arrival":
            if rng_used < n_random:
                interarrival = uniforme(minArrival, maxArrival)
                rng_used += 1
                heapq.heappush(events, Event(clock + interarrival, "arrival"))

            if in_service + queue < capacity:
                if in_service < servers:
                    service_time = uniforme(minService, maxService)
                    rng_used += 1
                    heapq.heappush(events, Event(clock + service_time, "departure"))
                    in_service += 1
                else:
                    queue += 1
            else:
                losses += 1

        elif event.type == "departure":
            in_service -= 1
            if queue > 0:
                queue -= 1
                service_time = uniforme(minService, maxService)
                rng_used += 1
                heapq.heappush(events, Event(clock + service_time, "departure"))
                in_service += 1

    # tempo simulado
    total_time = sum(state_time)

    print(f"Simulation G/G/{servers}/{capacity}")
    print(f"Arrival: {minArrival} ... {maxArrival}")
    print(f"Service: {minService} ... {maxService}")
    print(f"Total simulated time: {total_time:.4f}")
    print("------------------------------------------------")
    print("State    Time       Probability")
    for i, t in enumerate(state_time):
        prob = (t / total_time) * 100 if total_time > 0 else 0
        print(f"{i:>3}   {t:.4f}      {prob:6.2f}%")
    print("------------------------------------------------")
    print(f"Number of losses: {losses}")


if __name__ == "__main__":
    random.seed(13)  
    N_RANDOM = 100000

    # Simulação 1: G/G/1/5
    simulate(2.0, 5.0, 3.0, 5.0, servers=1, capacity=5, n_random=N_RANDOM)

    # Simulação 2: G/G/2/5
    simulate(2.0, 5.0, 3.0, 5.0, servers=2, capacity=5, n_random=N_RANDOM)
