# Performance method

Run from a clean checkout with the pinned Python environment.

```sh
.venv/bin/python scripts/performance.py --runs 3 --out timings.json
```

Each repetition processes the 238 frozen requests in source order. A successful request includes parsing, constraint checks, mesh construction, independent readback, deterministic archive creation and verification by full regeneration. A rejected request includes processing up to its expected diagnostic. The timer excludes imports and includes the first cold invocation. The report groups samples by family and keeps all raw times, median and maximum. It checks that every complete result set has the same hash.

Peak RSS comes from the process high-water mark, converted from KiB on Linux. It includes interpreter and imported packages. The script does not measure browser frames, subprocesses or physical fabrication time. A different machine or system load may change timings. Treat these as observations for one workload.

The largest geometry is bounded by fixed family rules and the six-channel limit. Candidate orientations are evaluated in a finite set. The layer loop skips unchanged slabs. The server uses a single request handler with a five-second connection timeout. The slicer script limits each subprocess to 40 seconds and two threads, and each G-code read to 20 MB. No toolpaths are transmitted to printers.
