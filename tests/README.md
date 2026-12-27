# XFOIL validation

## Independent NACA 0012 screen

Run from the XFOIL root with a new output directory.

~~~powershell
python scripts/compare_naca0012.py C:/path/to/xfoil.exe C:/scratch/naca0012
~~~

This runs the [TMR sharp airfoil](https://tmbwg.github.io/turbmodels/naca0012_val.html)
at Mach 0.15 and Reynolds number six million. The coordinates use the original
formula extended to 1.008930411365 and rescaled. Force transition at 0.001
chord on both sides to approximate the turbulent case. Advance in one-degree
steps. The [CFL3D Spalart-Allmaras results](https://tmbwg.github.io/turbmodels/naca0012_val_sa.html)
use a different physical model. The pinned
[coefficient file](https://tmbwg.github.io/turbmodels/NACA0012_validation/n0012clcd_cfl3d_sa.dat)
is verified by SHA-256 after newline normalization. Only complete, finite
0, 10 and 15 degree results count. Inspect report.json and polar.txt.

Provisional screens of 0.10 absolute lift and 25% relative drag flag gross
discrepancies after initial characterization. Absolute lift avoids division
by zero. Drag is more sensitive to transition and separation. This comparison
does not determine stall accuracy or modify official parity acceptance.

The build script, parity harness, harness unit tests, and fixed official 6.996
Windows reference belong to this repository. They run without a VDS checkout.
The reference executable, DLLs, source archive, notices, and manifest were moved
byte-for-byte from VDS; their provenance and hashes are unchanged.

From this repository root:

```powershell
python -m pytest -q tests
python scripts/verify_xfoil_parity.py --output build/parity-new
```

The numerical gate requires Windows and MinGW GCC/GFortran (default
`C:/msys64/mingw64/bin`, override with `--compiler`). It builds candidates in the
new output directory. It never builds, downloads, replaces, or installs the
reference. All eight official-capacity comparisons and eight enlarged-capacity
cases execute both normal and bounds-checked candidates; convergence, malformed
outputs, missing angles, bounds errors, blocked execution and numerical
mismatches remain failures. Refinement tolerances are unchanged.

`--builds <previous-report-directory>` can reuse candidate binaries only when
source, compiler and binary hashes match. It still reruns every comparison.
Reference hashes and inventory are verified on every run. Output directories
must be fresh. Candidate builds never modify the installed runtime.

The repository's validation workflow runs harness regressions when XFOIL code,
build scripts, tests, or references change. The complete numerical comparison
is also required locally before affected merges; a green harness-only job is
not numerical sign-off. VDS runs these checks only for an XFOIL revision/build/
reference change or an explicit full-release request, not for simulator edits.
