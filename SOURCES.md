# SOURCES

All accessed 2026-12-09.

## Paper
- Long Pham, Feras A. Saad, Jan Hoffmann. Robust Resource Bounds with Static Analysis and Bayesian Inference. Proc. ACM Program. Lang. 8, PLDI, Article 150, June 2024. DOI https://doi.org/10.1145/3656380. Licence: ACM, copyright held by the authors (notice on page 1). Used for: method, evaluation, Table 1, Tables 2 to 11, Figures 1 to 24, Appendix B hyperparameters.
- Copy read: paper.pdf from Zenodo record 10.5281/zenodo.10937074, https://zenodo.org/records/10937074/files/paper.pdf, 53 pages, md5 96a8abe15cccc190aa314b242e0024d8, sha256 3a0ba59b8b22c186ad249e03510d0df99603fff01de164de39ec06b624c8db55. Stored in private/paper/, not redistributed.
- arXiv: the export.arxiv.org API query for the title phrase "Robust Resource Bounds" returned no entry, so no arXiv version was used.

## Artifact
- Zenodo record "Hybrid Resource-Aware ML", DOI https://doi.org/10.5281/zenodo.10937074, published 2024-04-06, licence CC-BY-4.0 (record field). Files: hybrid_aara.tar.gz (x86 Docker image, 2,871,391,530 bytes, md5 ebcbf487356888d22f1eb672ebac84a2, not downloaded), README.pdf (261,087 bytes, sha256 83d22ed9834d9a41a1d01aa5daa282f0eb0ffa9b437823a104e1e96074ce98d5, downloaded to private/paper/), paper.pdf (above). Used for: licence of the deposited artifact, artifact description.
- GitHub repository https://github.com/LongPham7/hybrid_aara_artifact, commit 202025425d37db2bcb84af010278cbfaa1158102 (2024-04-05 15:32:50 -0400), shallow clone in private/src/. No top-level LICENSE file: the Python code under benchmark_suite/ and the released result files are unlicensed and stay in private/. Used for: the released inference results for all 51 Table 1 cells (inference_result.json, input_data.json, config.json), the authors' scoring rule (find_invalid_input_coeffs, get_relative_gap_ground_truth, relative_errors.py, run_analysis.py), the Dockerfile toolchain list.
- raml/LICENSE in that repository: BSD 2-clause for RaML files ("Copyright (c) 2016, Jan Hoffmann, Shu-Chun Weng, and Ankush Das"), with the bundled OCaml 4.01.0 archive under QPL and LGPL 2 and the examples/compcert files under the INRIA Non-Commercial License Agreement. Used for: licence record only.
- volesti/LICENSE in that repository: GNU LGPL version 3. Used for: licence record only.

## Professor and department pages
- Homepage https://www.cs.cmu.edu/~janh/ ("Last updated: Mon Nov 2 16:24:07 EST 2026"). Used for: title, affiliation, news, links to recent papers.
- CSD directory page https://www.csd.cs.cmu.edu/people/faculty/jan-hoffmann. Used for: title, ORCID, courses, research summary.
- Team page https://www.cs.cmu.edu/~janh/team/. Used for: current group and the first author's current position.
- Projects page https://www.cs.cmu.edu/~janh/projects/. Used for: project list.
- CSD master's admissions page https://csd.cmu.edu/academics/masters/admissions. Used for: checking for faculty-contact rules (none found).

## Candidate discovery and licences
- OpenAlex works API, filter author.orcid:0000-0001-8326-0788 and from_publication_date:2023-01-01, https://api.openalex.org/works (25 results; 6 neonatology papers by a different Jan Hoffmann excluded). Used for: candidate list, authorship and affiliations, open-access URLs.
- Zenodo records API https://zenodo.org/api/records/ for 16916701 (Resource Decomposition artifact, CC-BY-4.0), 12669572 (Programmable MCMC artifact, CC-BY-4.0), 18504233 (Handling Exceptions and Effects artifact, CC-BY-4.0), 22931628 and 22929038 (Bao artifacts, MIT), 18348212 (LFPL mechanization, CC-BY-4.0). Used for: candidate artifact licences and sizes.

## Referenced methods (as cited by the paper, not downloaded)
- Volesti: Chalkis and Fisikopoulos, The R Journal 13(2), 2021, DOI 10.32614/RJ-2021-077.
- Reflective HMC on polytopes: Chalkis et al., ACM TOMS 49(2), 2023, DOI 10.1145/3589505.
