"""Build and simulate one realization of the pacemaker network."""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, Protocol
from numpy.typing import NDArray
import numpy as np

from math import sin, cos, pi
import random as rdm

from neuron import h

if not TYPE_CHECKING and __package__:
    from . import PN_Modeling as pnm
    from .oscillation import oscillation_frequency
else:
    # Historical cluster workers import this file as the top-level module network.
    import PN_Modeling as pnm
    from oscillation import oscillation_frequency


class TopologySampler(Protocol):
    def sample(self, population: range, k: int, /) -> list[int]: ...


def sample_topology(rng: TopologySampler) -> list[tuple[int, int]]:
    """Draw the historical projection pattern using the supplied random generator."""
    edges: list[tuple[int, int]] = []
    for source in range(87):
        pace = rng.sample(range(87), 6)
        relay = rng.sample(range(87, 107), 7)
        while source in pace:
            pace = rng.sample(range(87), 6)
        edges.extend((source, target) for target in pace + relay)
    return edges


def network_func(
    arr: tuple[Sequence[float] | NDArray[np.float64], int],
    edges: Iterable[Sequence[int]] | None = None,
) -> tuple[float, int]:
    """Return (oscillation frequency, row index) for one [EK, gKp, gKr] input."""
    LoParameters = arr[0]
    results_index = arr[1]
    # NEURON utilities
    h.cvode_active(1)
    h.finitialize(-65)
    h.celsius = 27
    # Biophysical parameters
    ek = LoParameters[0]
    ena = 50
    # Pacemaker cell soma specific
    ps_EL = - 70
    ps_gNa = 1.0
    ps_gK = LoParameters[1]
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
    rs_gK = LoParameters[2]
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
    n_pacemakers = 87
    n_relays = 20
    # Duration Parameters
    T_STOP = 100  # (ms)
    # Object storage
    pacemaker_cells = []
    relay_cells = []
    pace_network_graph = pnm.Graph()

    for source, target in sample_topology(rdm) if edges is None else edges:
        pace_network_graph.add_edge([source, target])
    for i in range(n_pacemakers + n_relays):
        pace_network_graph.add_vertex(i)
        if i < n_pacemakers:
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
    """
    Orient objects in 3D-space with polar coordinates (position, rotation)
    where the center of the coordinate system corresponds to
    the center of the pacemaker nucleus cell network.

    Default neuronal orientation before repositioning and rotation
    y    z         y
    ^  ^>          ^
    | /            | _______
    |/             |(       )_______________________________________
    |------>  (0,0)+(-So>ma-)______________Axon_____________________----> x
    |              |(_______)
    |              |
    V              v
    """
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

    # Begin simulation of model
    #print(f"Starting simulation {list(LoParameters)} on pc={pc.id()}")
    h.tstop = T_STOP
    h.run()

    return oscillation_frequency(pacemaker_cells, relay_cells, T_STOP), results_index
