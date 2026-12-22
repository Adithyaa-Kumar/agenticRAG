# NEXT_ACTION (exactly one)
Apply stress_patch.zip, run tests, then `python scripts\run_phase0.py --model primary --scale stress` (reuses cached D0-D2; ~66 queries x ~60 new D3 states; expect 2-4 h on the 3050, resumable). Then `python scripts\p1_baselines.py --model primary --scale stress --judge` and send the report.
