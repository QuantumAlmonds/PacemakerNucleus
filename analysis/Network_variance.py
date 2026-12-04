from __future__ import annotations

from collections.abc import Sequence

from math import sin, cos, pi, isclose
from neuron import h
import time
import random as rdm
import numpy as np
import pickle as pkl
import PN_Modeling as pnm
import faulthandler
import heapq


NetworkParameters = tuple[float, int, int, int, int]


def simulate_network(
    parameters: Sequence[NetworkParameters],
) -> tuple[NetworkParameters, float, float]:
    h.cvode_active(1)
    h.finitialize(-65)
    h.celsius = 27
    (ek, n_pacemakers, n_relays, n_p_p, n_p_r) = parameters[0]
    print((ek, n_pacemakers, n_relays, n_p_p, n_p_r))
    # Biophysical parameters
    ena = 50
    # Pacemaker cell soma specific
    ps_EL = - 70
    ps_gNa = 1.0
    ps_gK = 0.1
    ps_gL = 0.0001
    J = 30
    # Pacemaker cell axon specific
    pa_EL = - 70
    pa_gNa = 0.5
    pa_gK = 0.02
    pa_gL = 0.001
    M = 45
    # Relay cell soma specific
    rs_EL = -70
    rs_gNa = 0.75
    rs_gK = 0.1
    rs_gL = 0.0003
    K = 60
    # Relay cell axon specific
    ra_EL = -70
    ra_gNa = 0.5
    ra_gK = 0.05
    ra_gL = 0.001
    N = 40
    # Synapse Parameters
    conduct_rng = [0.5, 10]  # nS
    # Topology Parameters
    n_p2p_projections = n_p_p
    n_p2r_projections = n_p_r
    # Duration Parameters
    T_STOP = 100  # (ms)
    pacemaker_cells = []
    relay_cells = []
    pace_network_graph = pnm.Graph()
    for i in range(n_pacemakers + n_relays):
        # num vertices = num cells in network
        pace_network_graph.add_vertex(i)
        if i < n_pacemakers:  # LOOKING AT A PACEMAKER CELL
            p_p_projections = rdm.sample(range(0, n_pacemakers),
                                         n_p2p_projections)
            p_r_projections = rdm.sample(range(n_pacemakers,
                                               n_relays + n_pacemakers),
                                         n_p2r_projections)

            while i in p_p_projections:  # DON'T WANT TO SYNAPSE ONTO SELF
                p_p_projections = rdm.sample(range(0, n_pacemakers),
                                             n_p2p_projections)

            # Now have 2 unique lists of all cells that cell #i synapses to.
            # Add cell i's projections to graph
            all_projections = p_p_projections + p_r_projections
            for proj in all_projections:
                pace_network_graph.add_edge([i, proj])
            pacemaker_cells.append(
                pnm.PacemakerCell([ek, ena, ps_EL, ps_gNa, ps_gK, ps_gL, J],
                                  [ek, ena, pa_EL, pa_gNa, pa_gK, pa_gL, M],
                                  i))

        else:  # LOOKING AT A RELAY CELL
            # Relay cells don't synapse to anything.
            relay_cells.append(
                pnm.RelayCell([ek, ena, rs_EL, rs_gNa, rs_gK, rs_gL, K],
                              [ek, ena, ra_EL, ra_gNa, ra_gK, ra_gL, N],
                              i))
    all_cells = pacemaker_cells + relay_cells
    t_pace = pacemaker_cells[0]
    t_relay = relay_cells[0]
    len_pace = t_pace.give_len("soma") + t_pace.give_len("axon")
    len_relay = t_relay.give_len("soma") + t_relay.give_len("axon")
    dt_pace = 2 * pi / n_pacemakers
    dt_relay = 2 * pi / n_relays
    # First for relay cells (position, rotation)
    for relay, relay_cell in enumerate(relay_cells):
        relay_cell.set_position((len_relay + 10) * cos(pi + (dt_relay * relay)),
                          (len_relay + 10) * sin(pi + (dt_relay * relay)),
                          0)
        relay_cell.rotateZ(relay * (2 * pi / n_relays))
    # Second for pacemaker cells (position, rotation)
    for pace, pace_cell in enumerate(pacemaker_cells):
        pace_cell.set_position(
            (len_pace + len_relay + 10.001) * cos(pi + (dt_pace * pace)),
            (len_pace + len_relay + 10.001) * sin(pi + (dt_pace * pace)),
            0)
        pace_cell.rotateZ(pace * (2 * pi / n_pacemakers))
    # For dict entries, create a Synapse b/t the key cell & each payload cell.
    for key in pace_network_graph.vertices():
        pre_syn_cell = all_cells[key]
        for ident in pace_network_graph.edges_of_vertex(key):
            post_syn_cell = all_cells[ident]
            pre_syn_cell.add_synapse(post_syn_cell, conduct_rng)

    # Begin simulation of m odel
    # print(f"Starting simulation {list(LoParameters)} on pc={pc.id()}")
    h.tstop = T_STOP
    h.run()
    """
        Sustained Spontaneous Oscillation (SSO) detection

        First half of sim is EQ period
        Back half is analysis period

        Analysis criteria for SSO:
            - Cells continue firing till end of simulation
            - Cells fire synchronously
            - Cells fire more than once
            - F = 1/T measured from somata
            - At least one cell fires from each population
        """

    continue_firing = False
    has_fired_enough = False
    fire_synchronously = False

    pace_heap: list[tuple[float, int, list[float], list[float]]] = []
    relay_heap: list[tuple[float, int, list[float], list[float]]] = []
    for ident, cell in enumerate(all_cells):
        soma_v, axon_v, t_v = cell.give_spikes()
        soma_voltages = list(soma_v)
        s_half, a_half = cell.give_vec_halves()
        halfway_soma = list(s_half)
        n_spikes = len(soma_voltages)
        if n_spikes > 1:
            f_soma = 1 / (soma_voltages[-1] - soma_voltages[-2]) * 1000
            if not has_fired_enough:
                has_fired_enough = True
        else:
            f_soma = 0
        if ident < 87:
            heapq.heappush(pace_heap,
                           (f_soma, ident, soma_voltages, halfway_soma))
        else:
            heapq.heappush(relay_heap,
                           (f_soma, ident, soma_voltages, halfway_soma))
    fastest_pace = max(pace_heap)
    fastest_relay = max(relay_heap)

    # If freqs > 0 then determine if continue firing
    pace_voltages = fastest_pace[2]
    relay_voltages = fastest_relay[2]
    pace_mem = fastest_pace[3]
    relay_mem = fastest_relay[3]
    try:
        if (T_STOP - pace_voltages[-1]) < (T_STOP / 3 + 7) \
                and (T_STOP - relay_voltages[-1]) < (T_STOP / 3 + 7):
            continue_firing = True
    except:
        continue_firing = False
    if np.isclose(fastest_pace[0], fastest_relay[0], rtol=0.50):
        fire_synchronously = True

    if continue_firing \
            and has_fired_enough \
            and fire_synchronously:
        pace_amplitude = max(pace_mem[len(pace_mem) // 2:]) \
                         - min(pace_mem[len(pace_mem) // 2:])
        relay_amplitude = max(relay_mem[len(relay_mem) // 2:]) \
                          - min(relay_mem[len(relay_mem) // 2:])
        freq = fastest_relay[0]
    else:
        pace_amplitude = 0
        relay_amplitude = 0
        freq = 0
    print(f"Network f={freq} pA={pace_amplitude} rA={relay_amplitude}")
    return (ek, n_pacemakers, n_relays, n_p_p, n_p_r), freq, relay_amplitude


if __name__ == '__main__':

    h.nrnmpi_init()
    pc = h.ParallelContext()
    faulthandler.enable()
    h.load_file("nrngui.hoc")

    # Build out parameters
    eks = [float(i) for i in range(-75, -49)]
    for i in [i + 0.5 for i in range(-75, -50)]:
        eks.append(i)
    eks.sort()
    independent_pacemaker = [70, 78, 87, 96, 104]
    independent_relay = [16, 18, 20, 22, 24]
    independent_p_p = [4, 5, 6, 7, 8]
    independent_p_r = [5, 6, 7, 8, 9]
    # (ek, n_relays, n_pacemakers, n_p_p, n_p_r)
    pacemaker_variation = [(ek, p, 20, 6, 7) for ek in eks for p in
                           independent_pacemaker]
    relay_variation = [(ek, 87, r, 6, 7) for ek in eks for r in
                       independent_relay]
    p_p_variation = [(ek, 87, 20, p_p, 7) for ek in eks for p_p in
                     independent_p_p]
    p_r_variation = [(ek, 87, 20, 6, p_r) for ek in eks for p_r in
                     independent_p_r]
    variations = [("pacemaker_variation", pacemaker_variation),
                  ("relay_variation", relay_variation),
                  ("p_p_variation", p_p_variation),
                   ("p_r_variation", p_r_variation)]

    pc.runworker()
    for title, nodes_variation in variations:
        results_dict = {}
        # Submit jobs to be run from parameter combos
        for node in nodes_variation:
            pc.submit(simulate_network, [node])

        while pc.working():
            (ek, n_pacemakers, n_relays, n_p_p, n_p_r), freq, amp = pc.pyret()
            results_dict[(ek, n_pacemakers, n_relays, n_p_p, n_p_r)] = freq, amp

        with open(f"results_{title}.pkl", 'wb') as f:
            pkl.dump(results_dict, f)
    pc.done()
    h.quit()
