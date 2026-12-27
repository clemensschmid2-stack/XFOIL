"""Report XFOIL differences from the NASA TMR sharp NACA 0012 case."""

import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

REFERENCE = Path(__file__).with_name("n0012clcd_cfl3d_sa.dat")
SHA = "b07afec6ce3ae4bf2f2d1a1d53785fde0a5ca68481a0d4186aa92754d811944e"


def section():
    # Close and rescale the original NACA section exactly as specified by TMR.
    end = 1.008930411365
    for i in range(-100, 101):
        x = end * (1 - math.cos(math.pi * i / 100)) / 2
        y = 0.6 * (
            0.2969 * math.sqrt(x)
            - 0.1260 * x
            - 0.3516 * x**2
            + 0.2843 * x**3
            - 0.1015 * x**4
        )
        yield x / end, (y if i <= 0 else -y) / end


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    solver = args.solver.resolve(strict=True)
    data = REFERENCE.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Unexpected NASA reference bytes")
    ref = [
        list(map(float, s.split())) for s in data.decode().splitlines()[4:] if s.strip()
    ]
    work = args.output.resolve()
    work.mkdir(parents=True, exist_ok=False)
    coords = "".join(f"{x:.14f} {y:.14f}\n" for x, y in section())
    (work / "foil.dat").write_text("TMR sharp 0012\n" + coords, encoding="ascii")
    commands = """PLOP
G

LOAD foil.dat
PANE
OPER
VISC 6000000
MACH 0.15
VPAR
XTR 0.001 0.001

ITER 300
PACC
polar.txt

ASEQ 0 15 1
PACC

QUIT
"""
    (work / "run.in").write_text(commands, encoding="ascii")
    with (work / "solver.log").open("w") as log:
        subprocess.run(
            [solver],
            cwd=work,
            input=commands,
            text=True,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=120,
        )
    lines = (work / "polar.txt").read_text().splitlines()
    header = " ".join(" ".join(lines).split())
    if not all(
        token in header
        for token in ("0.001 (top)", "0.001 (bottom)", "Mach = 0.150", "Re = 6.000 e 6")
    ):
        raise ValueError("Unexpected transition, Mach or Reynolds settings")
    start = next(i for i, line in enumerate(lines) if line.strip().startswith("---"))
    rows = {}
    for line in lines[start + 1 :]:
        if line.strip():
            a, cl, cd = map(float, line.split()[:3])
            if a in rows or not all(map(math.isfinite, (a, cl, cd))) or cd <= 0:
                raise ValueError(line)
            rows[a] = (cl, cd)
    differences = []
    for a, cl, cd in ref:
        if a not in rows:
            raise ValueError(f"No converged polar point at {a} degrees")
        lift, drag = rows[a]
        differences.append(
            {
                "alpha": a,
                "CL": lift,
                "CD": drag,
                "CFL3D_CL": cl,
                "CFL3D_CD": cd,
                "delta_CL": lift - cl,
                "delta_CD": drag - cd,
            }
        )
    failures = [
        row["alpha"]
        for row in differences
        if abs(row["delta_CL"]) > 0.10 or abs(row["delta_CD"] / row["CFL3D_CD"]) > 0.25
    ]
    report = {
        "failures": failures,
        "solver_sha256": hashlib.sha256(solver.read_bytes()).hexdigest(),
        "reference_sha256": SHA,
        "comparisons": differences,
    }
    output = json.dumps(report, indent=2, allow_nan=False)
    (work / "report.json").write_text(output + "\n")
    print(output)
    if failures:
        raise SystemExit(f"Outside screening limits at {failures} degrees")


if __name__ == "__main__":
    main()
