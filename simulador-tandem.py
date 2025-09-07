import random
import heapq

class Event:
    def __init__(self, time, type, queue_id):
        self.time = time
        self.type = type  # "arrival" ou "departure"
        self.queue_id = queue_id  # 0 = fila 1, 1 = fila 2

    def __lt__(self, other):
        return self.time < other.time

def uniforme(a, b):
    return a + (b - a) * random.random()

def simulate(n_random):
    minArrival1, maxArrival1 = 1.0, 4.0
    minService1, maxService1 = 3.0, 4.0
    servers1, capacity1 = 2, 3

    minService2, maxService2 = 2.0, 3.0
    servers2, capacity2 = 1, 5

    in_service = [0, 0]
    queue = [0, 0]
    losses = [0, 0]
    last_event_time = [0.0, 0.0]
    state_time = [[0.0 for _ in range(capacity1+1)],
                  [0.0 for _ in range(capacity2+1)]]

    clock = 0.0
    rng_used = 0
    events = []

    heapq.heappush(events, Event(1.5, "arrival", 0))

    while rng_used < n_random and events:
        event = heapq.heappop(events)
        clock = event.time
        qid = event.queue_id  

        state = in_service[qid] + queue[qid]
        state_time[qid][state] += clock - last_event_time[qid]
        last_event_time[qid] = clock

        if event.type == "arrival":
            if qid == 0 and rng_used < n_random:
                interarrival = uniforme(minArrival1, maxArrival1)
                rng_used += 1
                heapq.heappush(events, Event(clock + interarrival, "arrival", 0))

            capacity = capacity1 if qid == 0 else capacity2
            servers = servers1 if qid == 0 else servers2
            minService = minService1 if qid == 0 else minService2
            maxService = maxService1 if qid == 0 else maxService2

            if in_service[qid] + queue[qid] < capacity:
                if in_service[qid] < servers:
                    service_time = uniforme(minService, maxService)
                    rng_used += 1
                    heapq.heappush(events, Event(clock + service_time, "departure", qid))
                    in_service[qid] += 1
                else:
                    queue[qid] += 1
            else:
                losses[qid] += 1

        elif event.type == "departure":
            in_service[qid] -= 1
            if queue[qid] > 0:
                queue[qid] -= 1
                minService = minService1 if qid == 0 else minService2
                maxService = maxService1 if qid == 0 else maxService2
                service_time = uniforme(minService, maxService)
                rng_used += 1
                heapq.heappush(events, Event(clock + service_time, "departure", qid))
                in_service[qid] += 1

            if qid == 0:
                heapq.heappush(events, Event(clock, "arrival", 1))

    for qid in [0,1]:
        cap = capacity1 if qid == 0 else capacity2
        total_time = sum(state_time[qid])
        print(f"------------ QUEUE {qid+1} ------------")
        print(f"G/G/{servers1 if qid==0 else servers2}/{cap}")
        print(f"Total simulated time: {total_time:.4f}")
        print("State    Time       Probability")
        for i, t in enumerate(state_time[qid]):
            prob = (t / total_time) * 100 if total_time > 0 else 0
            print(f"{i:>3}   {t:.4f}      {prob:6.2f}%")
        print(f"Number of losses: {losses[qid]}")
        print("------------------------------------")

if __name__ == "__main__":
    random.seed(13)  # fixa semente
    simulate(100000)
