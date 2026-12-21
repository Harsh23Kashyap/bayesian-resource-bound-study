# SELECTION: Jan Hoffmann, Carnegie Mellon University

Checked 2026-12-09. Candidates are 2023 or later with Hoffmann as an author and a CMU affiliation in OpenAlex (ORCID 0000-0001-8326-0788) and on the paper or artifact record. Licences come from the Zenodo record licence field or from LICENSE files read in a clone, as stated per row. The paper was fixed in advance by the package brief and is kept unless it fails the feasibility gate.

Gate columns: authorship, open access, artifact, data, compute fit (CPU-only Apple laptop, free tools, no Docker), scale (can the headline effect be shown at the paper's own scale).

Substance scores: scientific value /30, centrality to Hoffmann's work /25, headroom for one new result /20, scale invariance /15, application and fit /10.

## 1. Robust Resource Bounds with Static Analysis and Bayesian Inference (chosen)
- Venue: PACMPL 8 (PLDI 2024), Article 150, DOI 10.1145/3656380
- Authors: Long Pham (CMU, first), Feras A. Saad (CMU), Jan Hoffmann (CMU, last)
- Open access: https://dl.acm.org/doi/pdf/10.1145/3656380 (OpenAlex oa_url) and paper.pdf in Zenodo 10.5281/zenodo.10937074 (53 pages with appendices A to C)
- Code: https://github.com/LongPham7/hybrid_aara_artifact at commit 202025425d37db2bcb84af010278cbfaa1158102 (2024-04-05). No top-level LICENSE file. The raml/ subtree has its own LICENSE (BSD 2-clause for RaML files, with the bundled OCaml compiler under QPL and LGPL 2 and CompCert-derived examples under the INRIA non-commercial licence). volesti/ carries LGPL 3. The Python scoring code in benchmark_suite/ has no licence, so it stays in private/ and is reimplemented for any public file.
- Data: released outputs for all 51 Table 1 cells (inference_result.json, input_data.json, config.json per cell) in the same repo, no licence. Zenodo 10937074 (CC-BY-4.0) holds an x86 Docker image of the same artifact (hybrid_aara.tar.gz, 2,871,391,530 bytes), paper.pdf and README.pdf.
- Gate: authorship pass; access pass; artifact pass; data pass; compute fit pass for re-scoring (a probe on 2026-12-09 ran the authors' soundness rule on all 51 released cells in seconds with numpy, 51 of 51 matched Table 1 to one decimal place); full re-inference fails here (OCaml 4.06, RaML, PyStan, Volesti with Intel MKL and an x86 CLP binary, packaged as an x86 Docker image); scale pass (re-scoring is at the paper's exact scale).
- Scores: scientific value 26, centrality 23, headroom 17, scale invariance 15, application and fit 10. Total 91 of 100.
- Why it won: it is the only candidate whose headline numbers can be rebuilt exactly from released outputs on this laptop, and its central claim (a posterior distribution over bounds with a fraction of sound draws) leaves a clear open question: which point of that distribution is safe to act on, and how much slack it costs.

## 2. Integrating Resource Analyses via Resource Decomposition
- Venue: PACMPL 9 (OOPSLA 2025), DOI 10.1145/3763798
- Authors: Long Pham (CMU, first), Yue Niu (National Institute of Informatics), Nathan Glover (CMU), Feras A. Saad (CMU), Jan Hoffmann (CMU, last)
- Open access: https://dl.acm.org/doi/pdf/10.1145/3763798 (OpenAlex oa_url)
- Code and data: Zenodo 16916701 "Artifact for Resource Decomposition", CC-BY-4.0 (record field); files resource-decomposition.tar.gz (2,067.5 MB) and resource-decomposition-artifact.tar.gz (41.6 MB). LICENSE inside not opened.
- Gate: authorship pass; access pass; artifact pass; data unknown; compute fit unclear (the 2 GB file is likely a container image; not verified); scale unknown.
- Scores: 24, 22, 14, 7, 5. Total 72.

## 3. Programmable MCMC with Soundly Composed Guide Programs
- Venue: PACMPL 8 (OOPSLA 2024), DOI 10.1145/3689748
- Authors: Long Pham (CMU, first), Di Wang (Peking University), Feras A. Saad (CMU), Jan Hoffmann (CMU, last)
- Open access: DOI landing page (OpenAlex lists it as open access)
- Code and data: Zenodo 12669572, CC-BY-4.0 (record field); guide_types.tar.gz (1,038.1 MB) and README.pdf. LICENSE inside not opened.
- Gate: authorship pass; access pass; artifact pass; data unknown; compute fit unclear (1 GB archive, toolchain not checked); scale unknown.
- Scores: 23, 18, 13, 7, 5. Total 66.

## 4. Handling Exceptions and Effects with Automatic Resource Analysis
- Venue: PACMPL (OOPSLA 2026), DOI 10.1145/3798207
- Authors: Ethan D. Chu (CMU, first), Yiyang Guo (CMU), Jan Hoffmann (CMU, last)
- Open access: https://www.cs.cmu.edu/~janh/assets/pdf/ChuGH26.pdf (linked from the homepage news)
- Code and data: Zenodo 18504233, CC-BY-4.0 (record field); raml-effects.tgz (30.6 MB). LICENSE inside not opened.
- Gate: authorship pass; access pass; artifact pass; data pass (benchmarks ship with the tool, not verified); compute fit weak (an OCaml build of RaML from source); scale pass if it builds.
- Scores: 22, 24, 10, 10, 3. Total 69. No probabilistic estimate, so little fit with a reliability question.

## 5. Efficient Cost Bounds with Linear Maps
- Venue: arXiv 2509.22982 (2025)
- Authors: David M. Kahn (CMU, first), Jan Hoffmann, Thomas Reps, Jessie Grosen (CMU, last)
- Open access: https://arxiv.org/pdf/2509.22982
- Code and data: not checked.
- Gate: authorship pass; access pass; artifact unknown; compute and scale unknown.
- Scores: 20, 20, 8, 5, 2. Total 55.

## 6. Worst-Case Input Generation for Concurrent Programs under Non-Monotone Resource Metrics
- Venue: Logical Methods in Computer Science 20(4:26), 2024
- Authors: Long Pham (CMU, first), Jan Hoffmann (CMU, last)
- Open access: https://lmcs.episciences.org/14999/pdf
- Code and data: not checked.
- Gate: authorship pass; access pass; artifact unknown; compute and scale unknown.
- Scores: 19, 18, 9, 5, 4. Total 55.

## 7. Bao: Automatic Region Placement and Memory Allocation for Intermittent Computing
- Venue: ASPLOS '27, DOI 10.1145/3845814.3850041
- Authors: Byeongjee Kang (CMU, first), Jan Hoffmann (CMU, middle), Limin Jia (CMU), Brandon Lucia (CMU), Feras A. Saad (CMU, last)
- Open access: https://www.cs.cmu.edu/~janh/assets/pdf/KangHJLS27.pdf (linked from the homepage news)
- Code and data: Zenodo 22931628 (bao-v1.0.1.zip, 5.6 MB) and 22929038 (MSP430 energy model, 10.4 MB), both MIT (record field).
- Gate: authorship pass (middle author); access pass; artifact pass; compute fit weak (intermittent-computing results depend on MSP430 hardware or its energy model); scale unknown.
- Scores: 21, 12, 9, 6, 3. Total 51.

## 8. Probabilistic Resource-Aware Session Types
- Venue: PACMPL 7 (POPL 2023), DOI 10.1145/3571259
- Authors: Ankush Das (listed with Amazon in OpenAlex, first), Di Wang (CMU), Jan Hoffmann (CMU, last)
- Open access: https://dl.acm.org/doi/pdf/10.1145/3571259 (OpenAlex oa_url)
- Code and data: not checked.
- Gate: authorship pass; access pass; artifact unknown; mostly a type-theory contribution with no measured estimate to stress.
- Scores: 20, 18, 5, 5, 2. Total 50.

## Not scored
- Big-Stop Semantics (POPL 2026, DOI 10.1145/3776718) and LFPL: Revisited and Mechanized (LICS 2026, DOI 10.4230/LIPIcs.LICS.2026.51): semantics and mechanization papers with no experiment to reproduce. Potential Functions as Types (arXiv 2607.08547): theory. Automatic Amortized Resource Analysis with Regular Recursive Types (LICS 2023): theory.

## Winner
Chosen paper: Robust Resource Bounds with Static Analysis and Bayesian Inference (PLDI 2024). It passes the gate for exact re-scoring of the released outputs; full re-inference is out of reach on this laptop and is recorded as such.
