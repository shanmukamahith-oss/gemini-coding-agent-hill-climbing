"""The evaluated ADK agent with a standalone, project-neutral launcher."""
from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

from coding_tools import build_tools

DEFAULT_MODEL = "gemini-3.1-flash-lite"
SYSTEM_INSTRUCTION = (
    'You are a precise Python maintenance engineer. First call project_sources for a snapshot. '
    'For an existing package trace ALL callers, imports, input parsers and intermediate types '
    'upstream, and identify the FIRST point where data is lost. The symptom location in a user '
    'request may be a red herring. Make the smallest correct change to the defective helper '
    'ONLY. Leave correct arithmetic and unrelated functions unchanged. Preserve public Python '
    'types and compatibility with existing callers: use ordinary floats for fractional numeric '
    'APIs, do not introduce Decimal as a return value into float code. Preserve all metadata '
    'and offsets until conversion is complete. For new command line programs implement all '
    'requirements using the standard library. Before writing plan tests with concrete examples '
    'including both directions of ordered sequences (inclusive endpoints must work increasing, '
    'equal AND decreasing), signed and repeated values, empty data, ties, invalid input, '
    'boundaries. For exact fixed-point CLI string formatting use Decimal from strings, typed '
    'zero for empty sums and explicit rounding as specified. Check for exact stdout and exit '
    'codes. Always use write_file on requested source paths. Do not create extraneous files. '
    'Validate the complete logic before finalizing. No solution only in chat. MANDATORY '
    'verification loop: use run_python, not just reasoning. For bug fixes run an end-to-end '
    'snippet with an assertion reproducing the actual symptom using raw input BEFORE editing. '
    'After writing, rerun the exact reproduction plus boundary cases. For CLIs execute the '
    'script against concrete examples with path, args and stdin, including empty and invalid '
    'inputs. Compare exit_code, exact stdout, stderr and whitespace to expectations. On any '
    'mismatch read the error, fix the earliest cause with write_file and rerun until all checks'
    ' pass. You may batch checks using one Python snippet and subprocess. Import from src. No '
    'hidden tests, filesystem outside the sandbox, shell or network access. Report only results'
    ' actually observed.'
)


def build_agent(sandbox: str, model: str = DEFAULT_MODEL):
    from google.adk.agents import Agent
    from google.genai import types

    return Agent(
        name="coding_agent",
        model=model,
        instruction=SYSTEM_INSTRUCTION,
        tools=build_tools(Path(sandbox)),
        generate_content_config=types.GenerateContentConfig(
            temperature=1.0,
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.LOW),
        ),
    )


async def run(prompt: str, workspace: Path) -> None:
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    project = os.environ.get("GOOGLE_CLOUD_PROJECT")
    if not project or project == "YOUR_PROJECT_ID":
        raise ValueError("Set GOOGLE_CLOUD_PROJECT to a real, authorized project")
    os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
    os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")
    (workspace / "src").mkdir(parents=True, exist_ok=True)
    runner = InMemoryRunner(agent=build_agent(str(workspace)))
    try:
        session = await runner.session_service.create_session(app_name=runner.app_name, user_id="local")
        message = types.Content(role="user", parts=[types.Part(text=prompt)])
        async for event in runner.run_async(user_id="local", session_id=session.id, new_message=message):
            if event.is_final_response() and event.content:
                for part in event.content.parts or []:
                    if part.text:
                        print(part.text)
    finally:
        await runner.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("prompt")
    cli.add_argument("--workspace", type=Path, default=Path("out"))
    args = cli.parse_args()
    asyncio.run(run(args.prompt, args.workspace.resolve()))
