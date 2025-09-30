#!/usr/bin/env python3

import random
import heapq
import yaml
import sys

class Event:
    def __init__(self, time, etype, qid, origin_external=False):
        self.time = float(time)
        self.type = etype            
        self.qid = int(qid)
        self.origin_external = origin_external

    def __lt__(self, other):
        return self.time < other.time

class SimulationEnd(Exception):
    pass

def uniform_draw(a, b):
    return a + (b - a) * random.random()

def load_model(path):
    with open(path, 'r', encoding='utf-8') as f:
        model = yaml.safe_load(f)
    return model

def simulate_from_model(model, n_random, seed=None, verbose=False):
    if seed is not None:
        random.seed(seed)

    first_external_arrival_time = model.get('global', {}).get('first_external_arrival_time', 0.0)

    raw_queues = model['queues']
    Q = len(raw_queues)

    servers = [None]*Q
    capacity = [None]*Q
    has_external_arrival = [False]*Q
    external_arrival_params = [None]*Q
    service_params = [None]*Q
    routing = [None]*Q

    for i, q in enumerate(raw_queues):
        servers[i] = int(q.get('servers', 1))
        cap = q.get('capacity', None)
        capacity[i] = None if cap is None else int(cap)
        if 'external_arrival' in q and q['external_arrival'] is not None:
            has_external_arrival[i] = True
            if q['external_arrival']['dist'] != 'uniform':
                raise NotImplementedError("erro desconhecido")
            external_arrival_params[i] = tuple(q['external_arrival']['params'])
        if 'service' in q and q['service'] is not None:
            if q['service']['dist'] != 'uniform':
                raise NotImplementedError("erro desconhecido")
            service_params[i] = tuple(q['service']['params'])
        else:
            raise ValueError(f"Queue {i} missing service specification")
        raw_r = q.get('routing', [])
        routing[i] = [(float(p), (None if d is None else int(d))) for p, d in raw_r]

    in_service = [0]*Q
    waiting = [0]*Q
    losses = [0]*Q

    state_time = [[0.0] for _ in range(Q)]  
    last_event_time = [0.0]*Q

    events = []
    clock = 0.0
    rng_used = 0

    scheduled_first = False
    for qid in range(Q):
        if has_external_arrival[qid] and not scheduled_first:
            heapq.heappush(events, Event(first_external_arrival_time, "arrival", qid, origin_external=True))
            scheduled_first = True

    def draw_uniform_and_count(a, b):
        nonlocal rng_used
        r = random.random()
        val = a + (b - a) * r
        rng_used += 1
        if rng_used >= n_random:
            raise SimulationEnd(val)
        return val

    def draw_routing_and_count():
        nonlocal rng_used
        r = random.random()
        rng_used += 1
        if rng_used >= n_random:
            raise SimulationEnd(r)
        return r

    def ensure_state_capacity(qid, state_index):
        if state_index >= len(state_time[qid]):
            extend = state_index + 1 - len(state_time[qid])
            state_time[qid].extend([0.0]*extend)

    try:
        while events:
            event = heapq.heappop(events)
            clock = event.time
            qid = event.qid

            cur_state = in_service[qid] + waiting[qid]
            ensure_state_capacity(qid, cur_state)
            state_time[qid][cur_state] += clock - last_event_time[qid]
            last_event_time[qid] = clock

            if verbose:
                print(f"[t={clock:.4f}] Event: {event.type} queue {qid} (in={in_service[qid]} wait={waiting[qid]})")

            if event.type == "arrival":
                if event.origin_external and has_external_arrival[qid]:
                    a, b = external_arrival_params[qid]
                    try:
                        inter = draw_uniform_and_count(a, b)
                    except SimulationEnd:
                        raise
                    heapq.heappush(events, Event(clock + inter, "arrival", qid, origin_external=True))

                cur_total = in_service[qid] + waiting[qid]
                cap = capacity[qid]
                if (cap is None) or (cur_total < cap):
                    if in_service[qid] < servers[qid]:
                        a, b = service_params[qid]
                        try:
                            st = draw_uniform_and_count(a, b)
                        except SimulationEnd:
                            raise
                        heapq.heappush(events, Event(clock + st, "departure", qid))
                        in_service[qid] += 1
                    else:
                        waiting[qid] += 1
                else:
                    losses[qid] += 1

            elif event.type == "departure":
                in_service[qid] -= 1

                try:
                    r = draw_routing_and_count()
                except SimulationEnd:
                    raise

                cum = 0.0
                dest = None
                for p, d in routing[qid]:
                    cum += p
                    if r < cum:
                        dest = d
                        break

                if dest is not None:
                    dest_cap = capacity[dest]
                    dest_total = in_service[dest] + waiting[dest]
                    if (dest_cap is None) or (dest_total < dest_cap):
                        if in_service[dest] < servers[dest]:
                            a, b = service_params[dest]
                            try:
                                st = draw_uniform_and_count(a, b)
                            except SimulationEnd:
                                raise
                            heapq.heappush(events, Event(clock + st, "departure", dest))
                            in_service[dest] += 1
                        else:
                            waiting[dest] += 1
                    else:
                        losses[dest] += 1

                if waiting[qid] > 0:
                    waiting[qid] -= 1
                    a, b = service_params[qid]
                    try:
                        st2 = draw_uniform_and_count(a, b)
                    except SimulationEnd:
                        raise
                    heapq.heappush(events, Event(clock + st2, "departure", qid))
                    in_service[qid] += 1

    except SimulationEnd as e:
        pass

    global_time = clock
    for q in range(Q):
        cur_state = in_service[q] + waiting[q]
        ensure_state_capacity(q, cur_state)
        rem = global_time - last_event_time[q]
        if rem > 0:
            state_time[q][cur_state] += rem
        total_time = sum(state_time[q])

        print(f"\n--- Queue {q} ({raw_queues[q].get('name','q'+str(q))}) ---")
        servers_descr = servers[q]
        cap_descr = "∞" if capacity[q] is None else capacity[q]
        print(f"G/G/{servers_descr}/{cap_descr}")
        print(f"Total time (queue): {total_time:.6f}")
        print(f"State   Time        Prob (%)")
        for i, t in enumerate(state_time[q]):
            prob = (t / total_time * 100) if total_time > 0 else 0.0
            print(f"{i:>3}   {t:10.6f}   {prob:7.4f}")
        print(f"Losses: {losses[q]}")

    print(f"\nGlobal simulation time: {global_time:.6f}")
    print(f"RNG used: {rng_used} (target was {n_random})\n")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python simulator.py model.yml N_random [seed]")
        sys.exit(1)
    model_path = sys.argv[1]
    N = int(sys.argv[2])
    seed = int(sys.argv[3]) if len(sys.argv) >= 4 else 13
    model = load_model(model_path)
    simulate_from_model(model, N, seed=seed, verbose=False)
