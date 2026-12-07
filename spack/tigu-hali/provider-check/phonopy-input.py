"""Create the two input files supplied by the AiiDA Phonopy calculation."""

import numpy as np
from phonopy import Phonopy
from phonopy.file_IO import write_force_constants_to_hdf5
from phonopy.structure.atoms import PhonopyAtoms

cell = PhonopyAtoms(
    symbols=["Si", "Si"],
    cell=5.4 * np.eye(3),
    scaled_positions=[[0, 0, 0], [0.25, 0.25, 0.25]],
)
ph = Phonopy(cell, supercell_matrix=np.eye(3, dtype=int), primitive_matrix=np.eye(3))
ph.save("phonopy.yaml")
spring = np.eye(3)
write_force_constants_to_hdf5(np.array([[spring, -spring], [-spring, spring]]))
