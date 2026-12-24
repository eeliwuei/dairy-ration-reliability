# Paper materials

`figures/` holds main-text Figs. 1–3 and a supplementary figure (`Fig4_failure_vs_shortage`) as PDF and PNG, together with
`figure_bindings.json`, which lists every plotted value and the SHA-256 of the aggregate table it was read
from. Regenerate them with `python extensions/figures/make_main_figures.py --data data/aggregate_results --out paper/figures`.
Main-text Fig. 4 is `Fig4_pool_size_cost.pdf`, drawn from Table S42.1 with
`python extensions/figures/make_pool_size_cost_figure.py paper/figures/Fig4_pool_size_cost.pdf`.
The manuscript sources are added at acceptance.
