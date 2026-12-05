# Code Appendix

This appendix identifies the code used to build the capstone analysis, figures, tables, and numerical checks. Raw Zillow downloads are not stored in the repository. Their source details are recorded in `docs/SOURCES.md`, and the raw files can be placed in `data/raw/` before running the pipeline.

Team repository: <https://github.com/ZainKhanGit/Capstone-DAT490>

## Reproduction sequence

1. Install the packages listed in `requirements.txt`.
2. Place the source files described in `docs/SOURCES.md` in `data/raw/`.
3. Set `CENSUS_API_KEY` for the Census API step.
4. Run `python src/run_pipeline.py` to rebuild the cleaned analysis files.
5. Run `python src/make_method_results.py` to estimate the event study, exposure models, prediction models, and clustering diagnostics (about 25 minutes).
6. Run `python src/robustness_event_studies.py` (flag-free and rent event studies) and `python src/hub_robustness.py` (employment-hub distance).
7. Set `PAPER_FIGS` to `1` when running `python src/make_figures.py` and `python src/make_method_figures.py` to use the final paper's figure style. Run `python src/make_two_center_compact.py` to rebuild the appendix figure.
8. Run `python src/audit_checks.py`, then `python report/make_tables.py`, `python report/make_method_tables.py`, and `python src/make_hub_tables.py` to rebuild the LaTeX tables.
9. Run `python src/check_final_paper.py` to verify the reported estimates, sample sizes, and diagnostic results it checks against the saved outputs.
10. To build the final PDF, run `xelatex Team10_Final_Paper.tex` twice from the `report/` directory. The committed figures and tables also support a build without refitting any models.

The final paper's results were produced by running steps 4 through 9 in sequence on December 5, 2026 with pandas 2.3, numpy 2.3, statsmodels 0.14, scikit-learn 1.7, and scipy 1.16. The cleaned data rebuilt from the raw files are identical to the committed versions. Tree-based model scores can differ in the second decimal place across scikit-learn versions.

## File guide

| Project component | Main files | Purpose |
|---|---|---|
| Data preparation | `src/01_zhvi_panel.py` through `src/08_growth.py` | Clean Zillow and Census inputs, assign metros, calculate distances, add geographic boundaries, and construct growth outcomes. |
| Pipeline control | `src/run_pipeline.py`, `src/config.py` | Run the numbered preparation steps in a consistent order and store shared settings. |
| Exploratory analysis | `notebooks/01_eda.ipynb`, `src/viz_eda.py` | Produce descriptive statistics, coverage checks, maps, gradients, and exploratory comparisons. |
| Formal methods | `notebooks/02_methods.ipynb`, `src/methods.py`, `src/make_method_results.py` | Estimate the event study, work-from-home exposure models, spatial diagnostics, prediction models, and price-path clusters. |
| Figures | `src/make_figures.py`, `src/make_method_figures.py`, `src/make_two_center_compact.py` | Rebuild the figures from cleaned data and saved analytical outputs. |
| Tables | `report/make_tables.py`, `report/make_method_tables.py` | Convert saved results into the tables used by the LaTeX report. |
| Robustness | `src/robustness_event_studies.py`, `src/hub_robustness.py`, `src/make_hub_tables.py`, `data/reference/employment_hubs.csv` | Flag-free and rent event studies; event study with distance to the nearest employment hub. |
| Validation | `src/check_final_paper.py`, `src/audit_checks.py`, `src/check_report_numbers.py`, `src/check_method_numbers.py` | Recompute reported values and flag inconsistencies between the analysis outputs and the report. |
| Data provenance | `docs/SOURCES.md` | Record the origin, vintage, and retrieval details for each input source. |

## Data and privacy notes

- `data/raw/` is excluded because it contains large third-party downloads that can be retrieved from the documented sources.
- `.env` files, API keys, and Python environment folders are excluded from version control.
- Clean analytical files are included so the reported results can be inspected without redistributing the complete raw downloads.
- All reported results are aggregated at the ZIP-code level. The project contains no individual-level or personally identifying data.

## Report connection

The paper's methods section describes the analytical design. This appendix provides the corresponding file-level map so that a reviewer can trace each reported result to the code that creates it.
