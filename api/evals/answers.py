"""Step 1 of the evaluation: runs synthetic cases through the real agents and saves the answers.

Run in the api folder with the normal environment: .venv\\Scripts\\python.exe -m evals.answers
It needs OPENAI_API_KEY and costs tokens. Nothing is written to the database.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from app.agents.graph import Workflow
from app.agents.llm import LLM, AgentError
from app.core.config import API_DIR, get_settings

CASES = Path(__file__).with_name("cases.json")
ANSWERS = API_DIR.parent / ".local" / "evals" / "answers.json"


async def answer(case: dict[str, Any]) -> dict[str, Any]:
    tokens = [0, 0]

    async def on_usage(_agent: str, _model: str, sent: int, received: int) -> None:
        tokens[0] += sent
        tokens[1] += received

    async def on_step(_step: dict[str, Any]) -> None:
        pass

    record = {**case, "answer": None, "error": None}
    llm = LLM(on_usage)
    try:
        async with asyncio.timeout(get_settings().agent_timeout_seconds):
            state = await Workflow(llm, on_step).run({"agent": case["agent"], "input": case["input"]})
        record["answer"] = state["result"].model_dump(mode="json")
    except (AgentError, TimeoutError) as exc:
        record["error"] = str(exc) or "The run took too long."
    finally:
        await llm.close()
    return {**record, "input_tokens": tokens[0], "output_tokens": tokens[1]}


async def main() -> int:
    settings = get_settings()
    if settings.openai_api_key is None:
        print("OPENAI_API_KEY is empty in api/.env. The evaluation needs a real provider.")
        return 1
    records = []
    for case in json.loads(CASES.read_text(encoding="utf-8")):
        record = await answer(case)
        records.append(record)
        print(f"{'failed' if record['error'] else 'answered':9} {case['name']}  {record['error'] or ''}")
    ANSWERS.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps({"model": settings.openai_model, "records": records}, indent=2)
    ANSWERS.write_text(content, encoding="utf-8")
    print(f"Saved to {ANSWERS}. Next: evals/score.py")
    return 1 if any(r["error"] for r in records) else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
