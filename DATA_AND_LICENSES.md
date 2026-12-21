# Data and licences

## Inputs (not included in this folder)

| Input | Source | Licence | How it is used |
|---|---|---|---|
| Released posterior samples of bounds, input data and configs for the 51 Table 1 cells (`benchmark_suite/*/inference_result.json`, `input_data.json`, `config.json`; 153 files, digest 889d7b59e3da1ba7c5389af6c8225ca1cb06bba113f0c6b2f9a16cd8b5cc48de) | https://github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102 | No licence file in the repository | Read locally and re-scored; not copied into public files. Fetch with the commands in environment/README.md. |
| The same artifact as an x86 Docker image, plus paper.pdf and README.pdf | Zenodo, DOI 10.5281/zenodo.10937074 | CC-BY-4.0 | Cited as the licensed archive. The image was not downloaded in full (the transfer stopped at about 15 MB), so the byte comparison with the GitHub files is unrun. |
| Paper text and printed tables | DOI 10.1145/3656380 (PACMPL 8, PLDI 2024, Article 150) | As published | Table 1 and Table 9 values transcribed into src/reported_values.json for comparison. |

The authors' Python scoring code in the artifact is unlicensed and is not used or copied; src/ reimplements the scoring from the paper's definitions.

## Outputs (included)

- `results/`: numbers derived from the released samples (fractions, gaps, quantiles, log ratios, bootstrap intervals), receipts and validation records. Released by this study under the MIT licence in LICENSE; they contain no copied sample arrays.
- `website/dist/data.json`: a projection of `results/` and `claims.json` for the site.

## Third-party code and fonts

See THIRD_PARTY_NOTICES.md (tasteskill kit files, MIT; Manrope and JetBrains Mono, SIL OFL 1.1; Lucide icons, ISC; Vite and TypeScript, MIT, build only). Python dependencies: numpy 2.1.3 (BSD 3-clause) and pytest 8.3.4 (MIT), pinned in environment/uv.lock.
