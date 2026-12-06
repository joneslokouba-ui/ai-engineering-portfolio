# ADR-001: Splice-junction classification as the DNA task

**Status:** Accepted

## Context
Module 16 links the CNN work (Modules 14-15) to genomics, next to Module 11 (Helix). Many genetic disorders involve splicing errors, and recognising splice sites from raw sequence is a standard task for 1D convolutional networks, where first-layer filters act as motif detectors.

## Decision
- Dataset: UCI "Molecular Biology: Splice-junction Gene Sequences". Each example is a 60-nucleotide window labelled EI (donor, exon to intron), IE (acceptor, intron to exon) or N (neither). Public data, no patient information.
- Encoding: one-hot over A, C, G, T. IUPAC ambiguity codes (N, D, R, S and others) spread weight evenly over the possible bases.
- Duplicate sequences are removed before splitting; a sequence carrying conflicting labels is removed entirely.
- Stratified 70/15/15 split, one fixed seed. The test split is scored once.
- `python train.py --synthetic` builds fake DNA with planted motifs to smoke-test the pipeline. Its output is never reported as a result.

## Consequences
- This is a sequence-level classification task. It does not predict, diagnose or classify any genetic disorder, and the link to Helix is conceptual.
- The dataset contains related sequences from similar genes, so a random split can overstate how well the model generalises to new genes (see ADR-002).