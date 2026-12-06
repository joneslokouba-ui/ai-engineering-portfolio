# ADR-003: Add a position-aware architecture after the baseline beat the CNN

**Status:** Accepted

## Context
The first run (architecture `pooled`) scored test macro-F1 0.833 against 0.943 for logistic regression on the flattened one-hot sequence. In this dataset the junction always sits at the same place in the 60-nt window, and the signals (donor GT, acceptor AG plus a pyrimidine-rich stretch) occupy fixed positions. Global max pooling throws away *where* a motif fires, while the linear baseline learns a separate weight for every position and base.

## Decision
- Add a second architecture, `positional`: first-layer motif filters, then Flatten (position kept), then a small regularised dense layer.
- Compare architectures on the **validation** split only. The test split is scored once, for the architecture chosen on validation.
- Keep the first-run results (`pooled`, scored on test) in the model card as the first run, unchanged.

## Disclosure
The test split was already seen once before this architecture was designed, so the design was motivated by a test-set result. The architecture choice itself is made on validation, but the test score of the positional model is not a fully untouched estimate. Any further tuning needs a fresh split or cross-validation.

## Consequences
- If `positional` does not beat logistic regression, the honest conclusion is that a linear position-specific model suffices for this benchmark, and that is reported as is.