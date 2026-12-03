# Mall simulation – code, results, report

* `REPORT.pdf` / `REPORT.md` – the report (`REPORT_template.md` + `build_report.py` assemble it from the generated tables)
* `config.py sim.py entities.py resources.py places.py distributions.py performance.py` – the simulator
* `validate.py` – verification tests → `results/validation.txt`
* `experiments.py` – the 8 experiments, 200 replications each → `results/*.csv`
* `analysis.py` – figures (`figures/`) and report tables (`results/tables/`)
* `main.py` – one simulated day with plots

Reproduce:
`pip install -r requirements.txt && python validate.py && python experiments.py --reps 200 && python analysis.py && python build_report.py`

Seeds are 10000 + replication number, so results are identical on every run
(Python 3.13, numpy, scipy, matplotlib, pandas).
