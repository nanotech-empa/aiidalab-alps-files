"""Solve a selected determinant problem, retaining signed CI vectors on their exact keys."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from time import monotonic
from importlib.metadata import version

import numpy as np
import fulqrum as fq
from fulqrum.convert import fcidump_to_fq_fermionic_op


def digest(path):
    with open(path, "rb") as src:
        return hashlib.file_digest(src,"sha256").hexdigest()


def solve(args):
    comm=None
    ranks=1
    rank=0
    device_names=[]
    if args.backend=="gpu":
        import cupy as cp
        from mpi4py import MPI
        from fulqrum.gpu import distributed_primme_eigsh
        from fulqrum.gpu.full_strs import FullStrsGPUHamiltonian
        comm=MPI.COMM_WORLD
        rank,ranks=comm.rank,comm.size
        from socket import gethostname
        count=cp.cuda.runtime.getDeviceCount()
        if count<1:raise RuntimeError("Allocated MPI rank sees no CUDA device")
        local_rank=int(os.environ.get("SLURM_LOCALID",os.environ.get("OMPI_COMM_WORLD_LOCAL_RANK","0")))
        device=cp.cuda.Device(local_rank % count)
        device.use()
        device_names=comm.allgather((gethostname(),device.pci_bus_id))
        if len(set(device_names))!=ranks:raise ValueError("MPI ranks must use distinct GPUs")
    start=monotonic()
    values=np.load(args.determinants,allow_pickle=False)
    if values.ndim!=1 or values.dtype!=np.uint64:raise ValueError("Expected uint64 packed determinant keys")
    if len(values)!=len(np.unique(values)):raise ValueError("Duplicate input determinant")
    operator=fcidump_to_fq_fermionic_op(args.fcidump).extended_jw_transformation()
    width=int(operator.width)
    if width%2 or not 2<=width<=64:raise ValueError("Expected 1--32 spatial orbitals")
    norb=width//2
    mask=np.uint64((1<<norb)-1)
    alpha=values&mask
    beta=values>>np.uint64(norb)
    sector=[int(alpha[0]).bit_count(),int(beta[0]).bit_count()]
    if (np.any(np.bitwise_count(alpha)!=sector[0]) or np.any(np.bitwise_count(beta)!=sector[1]) or np.any(beta>mask)):
        raise ValueError("Input keys contain incompatible electron sectors")
    op,constant=operator.remove_constant_terms()
    op.set_type(2)
    if args.backend=="gpu":
        h=FullStrsGPUHamiltonian(op,np.column_stack((alpha,beta)),comm=comm,engine="general")
        if comm.allreduce(h.n_local)!=len(values):raise ValueError("Distributed basis size changed")
        local_keys=np.asarray(h.keys,dtype=np.uint64).reshape(-1,2)
        ordered=local_keys[:,0]|(local_keys[:,1]<<np.uint64(norb))
    else:
        space=fq.Subspace([[format(int(v),f"0{width}b") for v in values]])
        h=fq.SubspaceHamiltonian(op,space)
        ordered=np.sort(values)
    build_seconds=monotonic()-start
    start=monotonic()
    if comm is None:
        from scipy.sparse.linalg import eigsh
        energy,vec=eigsh(h,k=args.roots,which="SA",tol=args.tol/10,v0=np.random.default_rng(20261128).normal(size=len(values)))
        residual=[float(np.linalg.norm(h@vec[:,i]-e*vec[:,i])) for i,e in enumerate(energy)]
        products={}
    else:
        energy,vec,stats=distributed_primme_eigsh(h,k=args.roots,tol=args.tol,which="SA",
                precond_diag_local=h.diag_local,return_stats=True,gpu=True)
        vec=cp.asnumpy(vec) if isinstance(vec,cp.ndarray) else np.asarray(vec)
        residual=[float(np.sqrt(comm.allreduce(np.linalg.norm(h.matvec(np.ascontiguousarray(vec[:,i]))-e*vec[:,i])**2))) for i,e in enumerate(energy)]
        products={"matvecs":int(stats["numMatvecs"])} if "numMatvecs" in stats else {}
    energies=np.asarray(energy)+float(np.real(constant))
    if not np.isfinite(energies).all() or not np.isfinite(residual).all() or max(residual)>max(1.e-7,args.tol*10):
        raise ValueError(f"Eigenpair residual check failed: {residual}")
    nlocal=len(ordered)
    if comm:
        sizes=comm.gather(nlocal,root=0)
        from mpi4py import MPI
        full_keys=np.empty(len(values),dtype=np.uint64) if rank==0 else None
        all_vec=np.empty((args.roots,len(values)),dtype=np.float64) if rank==0 else None
        comm.Gatherv(ordered,[full_keys,sizes,MPI.UINT64_T] if rank==0 else None,root=0)
        for i in range(args.roots):
            comm.Gatherv(np.ascontiguousarray(vec[:,i]),[all_vec[i],sizes,MPI.DOUBLE] if rank==0 else None,root=0)
        ordered=full_keys
        if rank==0:vec=all_vec.T
    if rank==0:
        if not np.array_equal(np.sort(ordered),np.sort(values)):raise ValueError("Output keys differ from input")
        if not np.allclose(vec.T@vec,np.eye(args.roots),atol=1e-7):raise ValueError("Invalid eigenvector norms")
        np.savez("states.npz",determinant_uint64=ordered,ci_vectors=vec,energies_hartree=energies)
        result=dict(backend=args.backend,fulqrum=version("fulqrum"),dimension=len(values),nelec=sector,
            spatial_orbitals=norb,ranks=ranks,devices=device_names,hamiltonian_sha256=digest(args.fcidump),
            determinants_sha256=digest(args.determinants),energies_hartree=energies.tolist(),
            residual_hartree=residual,build_seconds=build_seconds,solve_and_output_seconds=monotonic()-start,**products)
        Path("result.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(result),flush=True)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--backend",choices=["cpu","gpu"],required=True)
    ap.add_argument("--fcidump",required=True)
    ap.add_argument("--determinants",required=True)
    ap.add_argument("--roots",type=int,default=1)
    ap.add_argument("--tol",type=float,default=1e-9)
    solve(ap.parse_args())
