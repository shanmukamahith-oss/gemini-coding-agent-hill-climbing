# Why the total lost cents

The trace showed a read of the reporting function followed by a generated test. The agent read that test back as text. It never checked the output. Replacing the summation with decimal arithmetic left the failure in place.

An invoice for 12.99 reached the total as 12. The loader converted each input through `int(float(raw))`. A test built from pre-parsed values skipped the loader entirely. The first point of information loss was the conversion, so the smallest compatible fix preserved the existing numeric interface and removed the truncation.

Run `python reproduce.py` to compare both paths on synthetic data. The test uses a tolerance for the existing float API. A financial application that controls its own interface should define currency and rounding explicitly.

## What changed in the agent

1. Read source modules together before selecting an edit location.
2. Run a failing assertion on raw input, then repeat it after editing.
3. For a CLI, check the actual exit status and both output streams. Include empty input and reversed ranges.
4. Review task outcomes under the same model and thinking setting. Keep task descriptions, evaluation logs, and test fixtures outside the published repository.
