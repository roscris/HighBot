"""Run selected existing synthetic unit tests; no ROS or actuator connection."""
from pathlib import Path
import sys, unittest
root=Path(__file__).resolve().parents[1]
pkg=root/'software/ivts_core'
sys.path[:0]=[str(pkg/'ivts_core'),str(pkg/'tests')]
suite=unittest.defaultTestLoader.discover(str(pkg/'tests'))
result=unittest.TextTestRunner(verbosity=1).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)
