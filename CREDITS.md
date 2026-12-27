# What is not ours

Everything else in this repository is free under MIT or Apache-2.0.

## Inside the files

| What | Whose | Licence | Where |
|---|---|---|---|
| three.js, release 170, with its glTF loader | three.js authors | MIT, notice in `page/vendor/three/LICENSE` | `page/vendor/three/`, packed into `page/index.html` and `remixes/example/page.html` |
| Libre Franklin | The Libre Franklin Project Authors | SIL Open Font License 1.1, `page/fonts/libre-franklin-LICENSE` | `page/fonts/`, packed into both pages |
| Routed Gothic, cut down and renamed "Drawing Letter" | Darren Embry | SIL Open Font License 1.1, `page/fonts/routed-gothic-LICENSE.md` | the same |
| Architects Daughter | Kimberly Geswein | SIL Open Font License 1.1, `page/fonts/hand-LICENSE` | the same |
| The human knee in walking and running | Nuckols and others, PLOS ONE 2020, [doi 10.1371/journal.pone.0231996](https://doi.org/10.1371/journal.pone.0231996), data [doi 10.5061/dryad.ns1rn8pqc](https://doi.org/10.5061/dryad.ns1rn8pqc) | CC0 | `validation/gait_knee.csv`, and through it `page/data/gait.json` |
| One steel curve, M235-35A | [pyleecan](https://github.com/Eomys/pyleecan) | Apache-2.0 | `validation/saturation/bh_published.json` |

The fonts stay under their own licence, also when you take them out of the page.

## Numbers we read and quote

The papers, reports and data sheets themselves are not here. Follow the links.

| Source | Used for |
|---|---|
| Data sheets of TQ-Systems (ILM motors) and maxon (EC frameless DT) | the 21 motors we predicted. Every value with its link is in `validation/datasheets.json`. The points in `validation/tq_ilm_torque_current_digitised.json` were read off TQ's printed curves. maxon's own STEP files were measured and are not included |
| Oak Ridge National Laboratory, [ORNL/TM-2006/423](https://www.osti.gov/servlets/purl/890029) and ORNL/TM-2007/190 | measured torque of the motors of the 2004 Prius and the 2007 Camry |
| The material library of [FEMM](https://www.femm.info), in the [xfemm](https://github.com/crobarcro/xfemm) copy | four steel and cobalt-iron curves. They are not here; `validation/saturation/fetch_curves.py` gets them. Twelve numbers of one of them, "Vanadium Permedur", are quoted in `analysis/em/materials.py` |
| Nguyen, Coelho and Kim, [arXiv 2609.38405](https://arxiv.org/abs/2609.38405) | how heavy real actuators are |
| Cotter and others 2013, [PMC4064719](https://pmc.ncbi.nlm.nih.gov/articles/PMC4064719/) | peak moments in a squat |
| Makers and papers in `validation/benchmarks.md` | the rivals. Rows marked *snippet* come from search results, not from the maker's page |
| NASA and US Army reports on gears, lugs and titanium | tooth, wear and pin hole checks. Links stand beside each use in `analysis/`, `validation/gear/` and `frontier.jsonl` |
| Suppliers in `parts.csv` | names, sizes and weights of parts to buy. The names belong to their owners. None of them has seen this work |

`frontier.jsonl` and the files in `frontier/` quote about 50 books, papers and reports in a few words each, at most 244 characters, with author, year, page and link. Those words are their authors'.

## Programs it was made with

None of them is copied here: NumPy, SciPy, Numba, build123d on Open CASCADE, trimesh, Shapely, manifold3d, Matplotlib, esbuild, Blender, FEniCSx, gmsh, CalculiX and NGSolve.
