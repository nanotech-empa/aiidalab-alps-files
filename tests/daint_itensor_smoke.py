"""Run in a new scratch directory inside a one-node, one-task Slurm allocation."""

import csv
import json
import math
import os
import subprocess
import time
from pathlib import Path


BIN = Path("/user-environment/native/itensor/bin")


def run_driver(name, filename, inputs, status_file):
    with Path(filename).open("x") as stream:
        json.dump(inputs, stream)
    subprocess.run([BIN / name, filename], check=True)
    return json.loads(Path(status_file).read_text())


def main():
    threads = int(os.environ["SLURM_CPUS_PER_TASK"])
    ground = run_driver(
        "itensor-spin-gs",
        "ground_state.json",
        {
            "format_version": 1,
            "parameters": {
                "model": "mixed_spin_heisenberg_graph_v1",
                "site_spins": [0.5] * 4,
                "length": 4,
                "exchange_edges": [{"i": i, "j": i + 1, "J_meV": 1.0} for i in (1, 2, 3)],
                "target_twice_sz": 0,
                "seed": 42,
                "threading_mode": "blocksparse",
                "dmrg_cutoff": 1e-10,
                "spectral_cutoff": 1e-8,
                "energy_precision_meV": 1e-8,
                "highest_energy_precision_meV": 1e-7,
                "initial_linkdim": 4,
                "excited_states": 0,
                "excited_state_penalty_meV": 10.0,
                "temperature_K": 0.1,
                "symmetry_tolerance": 1e-5,
                "omega_max_meV": 2.0,
                "omega_smearing_meV": 0.2,
                "try_doubleN": False,
            },
        },
        "gs_status.json",
    )
    exact_meV = -(3 + 2 * math.sqrt(3)) / 4
    assert ground["state"] == "complete" and ground["ground_states"] == 1, ground
    assert math.isclose(ground["ground_energy_meV"], exact_meV, abs_tol=1e-7), ground
    # Leave time for the driver to publish its status before the allocation ends.
    end_time = int(os.environ["SLURM_JOB_END_TIME"])
    segment_seconds = end_time - int(time.time()) - 120
    if segment_seconds <= 0:
        raise RuntimeError("No time left in the allocation for the spectral check")
    segment = run_driver(
        "itensor-spin-segment",
        "segment.json",
        {
            "format_version": 1,
            "segment_index": 0,
            "parameters": {
                "backend": "streaming",
                "threading_mode": "blocksparse",
                "chebyshev_convention": "chebyshev-2n-minus-1-v2",
                "checkpoint_every": 4,
                "heartbeat_every": 4,
            },
            "layout": {
                "nodes": 1,
                "processes_per_node": 1,
                "threads_per_process": threads,
                "internal_stop_seconds": segment_seconds,
            },
            "workers": 1,
            "ground_state": "gs_checkpoint.jld2",
            "output_state": "state",
            "status_file": "segment_status.json",
            "summary_file": "segment_summary.json",
        },
        "segment_status.json",
    )
    assert segment["state"] == "complete" and segment["completed_tasks"] == 12, segment
    with Path("compact_result/spectrum.tsv").open() as spectrum:
        rows = list(csv.DictReader(spectrum, delimiter="\t"))
    assert {int(row["site"]) for row in rows} == {1, 2, 3, 4}
    assert all(math.isfinite(float(row[k])) for row in rows for k in ("omega_meV", "chi"))
    assert any(abs(float(row["chi"])) > 0 for row in rows)
    print(f"Ground state {ground['ground_energy_meV']:.10f} meV, 12 tasks, {len(rows)} spectrum rows")


if __name__ == "__main__":
    main()
