# Usage

```
uefile sample --out ./tmp
uefile validate ./tmp/penflow.ue.json --results ./tmp/penflow.results.csv
uefile check ./tmp/penflow.ue.json --results ./tmp/penflow.results.csv
uefile build ./tmp/penflow.ue.json --results ./tmp/penflow.results.csv --out-dir ./tmp/out
uefile plan --p 0.1 --confidence 0.95 --groups 2
uefile bound --n 15 --events 0
```

Exit codes: 0 success, 1 data or validation error, 2 usage error, 3 blockers present with `--fail-on-blocker`.

CI gate example:

```
uefile check device.ue.json --results results.csv --fail-on-blocker
```

Python API:

```python
from pathlib import Path
from ue_file.loader import load_project, load_results
from ue_file.verification import analyse

project = load_project(Path("device.ue.json"))
results = load_results(Path("results.csv"), project)
print(analyse(project, results)["ready"])
```
