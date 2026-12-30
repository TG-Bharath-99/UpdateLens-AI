# Interpreting results

## Matched statistics
A candidate must be within 14 days on either side of a detected event. Exclude the exact event time, the first 30 minutes after boot, and detected indexing, antivirus or servicing activity. Group by AC state, power plan, uptime below/above two hours, active-name bands of five and total process bands of 50. Missing plan or AC values form unknown groups. Retain observations at least five minutes apart per side and select the group maximizing the smaller count. Require five per side.

For CPU and RAM separately, report medians, baseline median absolute deviation (MAD) and relative change 100 × (after − before) / before. Zero denominators produce null. A meaningful move is at least max(5 percentage points, 3 × MAD) from the pre-event median. One high metric indicates degradation unless the other is low, which is mixed. Lower use is interpreted symmetrically.

- Temporary Degradation requires at least two earlier high readings and three most recent readings within bounds.
- Persistent Degradation requires a high majority, three most recent high readings and at least 24 hours between first and last high.
- Improved requires a lower majority and three recent lower readings.
- Stable requires at least 80% within bounds including the last three, after checking recovery.
- Remaining cases are Inconclusive.

These heuristic rules measure resource demand. They cannot establish latency, user experience or causal impact. Review concurrent updates and unrelated workload changes.

## Isolation Forest v1
Only validated device records are eligible. Exclude the current sample, flagged maintenance, early uptime, event UTC dates and the following UTC day. Match model, CPU description and memory. Estimate boot sessions from timestamp minus uptime rounded to five minutes. Thin to five-minute spacing.

An experimental target is 500–1,000 readings. Require at least 500, seven UTC days, three sessions with 30 readings each, two activity bands with 40 each and at least five distinct CPU and RAM values each. Review normal operating conditions before requesting training. These checks cannot certify normality.

Use finite CPU %, RAM %, active process name count, process count and uptime seconds. Require variation in every training column. Fit Pandas/NumPy features through RobustScaler and 150 scikit-learn Isolation Forest trees with seed 42 on the first 80% chronologically. Count flags on the remaining 20%. The holdout measures flag frequency without labels. Accuracy, false-positive rate and real-world validity remain unknown.

Joblib persists the pipeline, device descriptor, version, cutoff, training medians and holdout counts. Retraining replaces the local artifact. Score the latest clean, later reading using decision_function. Negative values indicate outliers. Display raw differences from training medians for inspection. These differences are descriptive and scores are uncalibrated. Statistical classifications remain independent. Synthetic tests use disposable directories only.

## Reload verification
tests/persistence.py trains on the same isolated fixture as the automated tests. A second process compares the saved score and holdout count after loading the artifact. This verifies serialization independently of in-memory state. It cannot establish field performance.

## Immediate reports and preparation rules
For a numeric pair x and y report y minus x, its absolute magnitude and 100 times the signed difference divided by x when x is nonzero. Utilization and battery levels also show percentage points. Missing values remain undefined. The chart uses paired percentages. Counts, watts and seconds use their original units. Descriptive direction never determines the long-term label. If a local model exists, score the selected after reading only when eligible and later than the model cutoff.

The operational risk rules use the first matching condition. Firmware, BIOS or UEFI metadata gives High. Driver, preview, feature update or a possible or mandatory restart gives Moderate. A definition or security intelligence update with no restart reported gives Low. Other metadata gives Unknown. These preparation categories do not estimate failures, security severity or device-specific compatibility.
