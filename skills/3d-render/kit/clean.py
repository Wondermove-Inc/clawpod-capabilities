"""Take away everything the kit made in a project except the results: blender -b --factory-startup -P 3d-kit/kit/clean.py -- <project folder>
Only files that the kit wrote itself are removed; whatever else lies in 3d-kit stays and is named."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from own import KIT, Own                                             # noqa: E402

base = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv[:-1] else os.path.dirname(os.path.dirname(KIT))
Own(base).clean()
