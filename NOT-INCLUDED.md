# What is not in this repository

## Never made

- A knee. A coil, a gear or a bearing test.
- A motor drive, a circuit diagram or a board layout. The boards in the pictures are invented.
- A calculated leg. Thigh, shin, ankle and foot are drawn to look right.
- The film, the exploded picture and the close-ups the team still wanted.

## Left out

- **The finished solids of the dense model**, 9,188 of them. The team kept only the programs that make them, in `crew/`. They need manifold3d; `crew/run.sh` builds them. Nobody has run it since that night.
- **The pictures in full size.** The four newer ones were kept only 900 pixels wide.
- An earlier state of the page, from five hours before the last one, with 12,326 motors and an older design. Some of its numbers were withdrawn that same night.
- Large files that the programs write again: `analysis/search/systems.npz`, `analysis/search/elite.jsonl`, `page/data/search.json`.
- Four steel curves from the FEMM library, which has its own licence. `python validation/saturation/fetch_curves.py` gets them, and gives the same points the team used. Without them five programs in that folder stop (`own.py`, `compare.py`, `run_ipm.py`, `emf_check.py`, `write_prediction.py`). Nothing else needs them.
- maxon's STEP files, data sheets, papers and reports. They are linked instead.
- The agents' conversations and working instructions, and the history of the team's own repository.

## Changed

Against the team's own last files we changed the following. No size, no sum and no result was touched.

- `README.md`, `CREDITS.md`, `SIZES.csv` and this file are new. `questions.md` and `crew/README.md` are the team's notes under a new name.
- Everything under `cad/out/` has the bytes the team saved.
- `page/index.html` holds the team's page with its two blocks of data packed again as gzip, so that Disco can read them. They unpack to the same bytes. `page/build.mjs` and `page/src/util.js` now write and read gzip.
- Out of comments and notes came paths and limits of the computer it was made on, and remarks about how the work was handed out: `analysis/em/check_design_short.json`, `analysis/em/check_fenics.py`, `analysis/em/check_short.py`, `analysis/em/end_effect.py`, `analysis/em/end_effect_linear.json`, `analysis/structure/housing_fe.py`, `cad/NOTES.md`, `cad/actuator.py`, `check.sh`, `crew/LOOK.md`, `crew/kit.py`, `crew/layout.py`, `crew/output.py`, `crew/run.sh`, `crew/shoot.py`, `decisions.jsonl`, `frontier/edge/RESULT-3.md`, `frontier/edge/cycloid.sh`, `rebuild.sh`, `renders/mesh.py`, `renders/scene.py`, `validation/benchmarks.json`, `validation/benchmarks.md`, `validation/build_benchmarks.py`, `validation/build_datasheets.py`, `validation/datasheets.md`, `validation/saturation/README.md`, `validation/saturation/bh_published.json`, `validation/saturation/own.py`, `validation/second_code.md`.
- Small corrections: `design.json` said the motor was still being optimised, which was no longer true when the design was finished (the copy packed in the page still says so); `parts.csv`, `cad/tables.py` and `remixes/example/data/parts.csv` now say that one maker's page is gone; `validation/saturation/RESULT.md` now says that the team's history is not public; `faults.md`, in its note on the 7.7 %, points to the README.
- `crew/slot.py` made programs queue on a small computer. It now lets everything through.
- `making/moments.md`, the team's diary, has three entries fewer or shorter for the same reason.
