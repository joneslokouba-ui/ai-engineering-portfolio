# Model Card: Splice-junction 1D-CNN (learning project)

| Item | Detail |
|---|---|
| Status | Two runs complete. The first design (`pooled`) lost to logistic regression; the position-aware design (`positional`, ADR-003) matches or slightly exceeds it |
| Intended use | Portfolio demonstration of a 1D-CNN on DNA sequence data with honest baselines |
| Not intended for | Variant interpretation, diagnosis or any clinical or research decision |
| Data | UCI Splice-junction Gene Sequences (public): 60-nt windows labelled EI (donor) / IE (acceptor) / N (neither) |
| Input | One-hot DNA, shape (60, 4); IUPAC ambiguity codes spread evenly over possible bases |

## Data
3,190 raw sequences; 3,004 after removing duplicate or label-conflicting sequences.

| Split | EI | IE | N |
|---|---|---|---|
| Train | 475 | 470 | 1,157 |
| Validation | 102 | 101 | 248 |
| Test | 102 | 101 | 248 |

## First run: `pooled` architecture (test split, scored once)
| Model | Macro-F1 | Accuracy |
|---|---|---|
| Majority class | 0.237 | 0.550 |
| Logistic regression (flattened one-hot) | **0.943** | **0.956** |
| 1D-CNN, global max pool | 0.833 | 0.847 |

CNN per-class recall (95% Wilson interval): EI 0.902 (0.829 to 0.946), IE 0.762 (0.671 to 0.835), N 0.859 (0.810 to 0.897). The acceptor class (IE) is the weakest.

**Reading this:** the simple position-specific linear model clearly beats this CNN. Training accuracy reached about 0.90 while validation accuracy plateaued near 0.83, and early stopping ended training at epoch 23. A likely reason is that global max pooling discards position, whereas splice signals sit at fixed positions (see ADR-003). This is a hypothesis to test, not a finding.

## Second run: architectures compared on validation, test scored once
| Model | Validation macro-F1 | Test macro-F1 | Test accuracy |
|---|---|---|---|
| Logistic regression | 0.931 | 0.943 | 0.956 |
| 1D-CNN `pooled` | 0.820 | not re-scored | |
| 1D-CNN `positional` (chosen on validation) | **0.958** | **0.960** | **0.967** |

`positional` per-class recall on test (95% Wilson interval): EI 0.951 (0.890 to 0.979), IE 0.950 (0.889 to 0.979), N 0.980 (0.954 to 0.991). Early stopping restored the epoch-5 weights.

**Reading this:** keeping position information moved the CNN from 0.82 to 0.96 on validation, which supports the hypothesis in ADR-003. Against the linear baseline the gain is small: about 0.017 macro-F1 and roughly five more correct sequences out of 451 test sequences. On a test set this size that is within the range chance alone could produce, so the fair summary is that the positional CNN matches or slightly exceeds a strong linear baseline, not that it clearly beats it. Both models agree with the idea that splice signals sit at fixed positions.

## Explanation observations (from inspecting the app's plots)
- **Logistic-regression weights:** the strongest weights sit where splice biology says they should. For donors (EI), G and then T immediately after the junction, with weaker A and G signals a few positions later, in line with the GTRAGT consensus. For acceptors (IE), A then G immediately before the junction, plus a fainter C/T-rich stretch upstream (the polypyrimidine tract). The N panel mirrors these (absence of AG before and GT after the junction pushes towards N).
- **In-silico mutagenesis (one example, a correctly classified EI sequence, P=0.960):** sensitivity of the CNN is concentrated in the first two bases after the junction and around positions +5 and +6, with little elsewhere. One example is anecdotal, not a systematic average.
- These patterns show that both models rely on the known signal positions on this benchmark. They do not show biological mechanism.

## Limitations
- Small benchmark dataset (about 2,100 training sequences); related sequences from similar genes may sit on both sides of a random split, so scores may overstate performance on unseen genes.
- The test split was seen once (first run) before the positional architecture was designed (ADR-003); the architecture itself was chosen on validation.
- The CNN-versus-baseline gap is small and no significance test has been run.
- Explanations (position weights, in-silico mutagenesis) show model sensitivity, not biological mechanism.
- Window-level classification only; says nothing about whether a variant causes disease.
- One seed, one split.