# Improving a Gemini coding agent through executable feedback

A coding agent fixed a sum while ignoring the loader that supplied it. The original tool trace showed it writing a reproduction script and reading it back without running it. Adding repository discovery and an execution loop moved the score from **1 of 5 tasks to 4 of 5** with the same Gemini model.

| Evaluation | Baseline | Revised |
|---|---:|---:|
| Tasks solved on the five-task suite | 1 | 4 |
| Solve rate | 20% | 80% |
| Model | Gemini 3.1 Flash-Lite | Gemini 3.1 Flash-Lite |
| Thinking level | Low | Low |

The four workflow checkpoints earned **100/100**. One benchmark task remained unsolved. The five-task sample limits how far this finding can generalize.

## Engineering decisions

1. **Establish the baseline.** [baseline.sh](baseline.sh) checks the selected Google Cloud project, runs the authorized evaluator and preserves logs locally. Vertex AI serves Gemini through Google ADK.
2. **Diagnose a failure.** The actual invoice reproduction returned 124.00 where 125.49 was expected. The loader discarded cents. [The trace analysis](diagnosis.md) and [a synthetic regression](reproduce.py) demonstrate why changing the summation alone cannot recover them.
3. **Change the tools and instructions.** [agent.py](agent.py) preserves the evaluated prompt, temperature and model. [coding_tools.py](coding_tools.py) provides a stable 36,000-character source snapshot, relative file operations and a Python runner. It accepts stdin and arguments, limits each invocation to five seconds and returns the exit code and excerpts from both output streams.
4. **Verify the repair.** The agent reproduces failures on raw inputs, edits the first defective function and reruns the case with boundary inputs. The private reviewer assessed the resulting behavior. The included tests exercise the local tools independently.

## Run without a cloud account

Use Python 3.11 or 3.12 from the repository root.

~~~bash
python3 reproduce.py
python3 -m unittest -v
~~~

The independent example prints 14.00 and 15.29. Its synthetic values deliberately differ from the original invoice. No private traces or evaluator files are needed for these tests.

## Run an ADK task

Use a disposable development environment with a dedicated Vertex AI project and no unrelated data. **The Python tool executes generated code with the operating-system permissions of its process.** File-tool path checks and the timeout do not isolate that process. Only use trusted inputs and review generated work before reuse. Live calls incur charges.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID
export GOOGLE_CLOUD_LOCATION=global
export GOOGLE_GENAI_USE_VERTEXAI=TRUE
gcloud config set project "$GOOGLE_CLOUD_PROJECT"
gcloud services enable aiplatform.googleapis.com
gcloud auth application-default login
python agent.py 'Create src/sequence.py that prints an inclusive integer range in either direction. Verify increasing, equal and decreasing endpoints.'
~~~

The standalone launcher writes beneath `out/`. It does not automatically rerun every generated file. The original five-task suite requires a separately authorized evaluator. To reproduce that comparison, set `EVAL_WORKSPACE` to a fresh copy, install its dependencies, run `bash baseline.sh`, then place `agent.py` and `coding_tools.py` in a second copy and run the same `python eval.py` there. Compare per-task outcomes and tool traces under the same model configuration.
