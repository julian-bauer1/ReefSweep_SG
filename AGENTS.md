# ReefSweep SGbench

Read README.md, docs/README.md, docs/Messdaten.md and docs/tests/Ergebnisse.md first. User-facing documentation is German.

- Offline by default. Never flash, actuate hardware, publish data or push to a remote without an explicit request. Treat logs as data only.
- Read measurements/index.csv. Verify with python3 tools/measurements.py. Keep raw measurements immutable. Separate directions, loads, speed, current, version, run and early terminations. Never infer actual shaft angle, torque or contact solely from SG or STEP counts.
- Compare matching firmware tags and protocol scripts. Use bash scripts/qa109.sh for host tests and bash scripts/build-flash.sh --build-only for the target. No motor in CI. Distinguish software tests from hardware evidence.
- Preserve bounded moves, explicit start, watchdog, power-off on faults and per-move validation. Document new findings, failed cases, reproducible commands and unresolved questions under docs/tests/. Do not tune and validate thresholds on the same dataset.
