import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
import re

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from tools import TOOLS, set_sandbox

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_STEPS = 12
MAX_RETRIES = 6
LOG_DIR = Path(__file__).parent / "logs"

ROOT = Path(__file__).parent
TASK = "Jedan ili više testova u projektu pada. Pronađi uzrok i popravi."

def scenario_dir(name):
    return ROOT / "sandbox" if name == "add_bug" else ROOT / "scenarios" / name

SYSTEM_PROMPT = (
    "Ti si kodni agent. Radiš u malom Python projektu. "
    "Zadatak: pronađi zašto test pada i popravi KOD, nikako ne menjaj testove. "
    "Koristi alate: prvo pogledaj fajlove i pokreni testove, pa čitaj, popravi i ponovo pokreni testove. "
    "Kad svi testovi prolaze, ukratko objasni šta si promenio."
)

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=30000),
)

DECLARATIONS = [
    types.FunctionDeclaration(
        name="list_files",
        description="Izlistaj sve .py fajlove u projektu.",
    ),
    types.FunctionDeclaration(
        name="read_file",
        description="Pročitaj sadržaj fajla.",
        parameters={
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Putanja do fajla"}},
            "required": ["path"],
        },
    ),
    types.FunctionDeclaration(
        name="write_file",
        description="Upiši (prepiši) ceo sadržaj fajla.",
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Putanja do fajla"},
                "content": {"type": "string", "description": "Novi sadržaj fajla"},
            },
            "required": ["path", "content"],
        },
    ),
    types.FunctionDeclaration(
        name="run_tests",
        description="Pokreni pytest testove i vrati izlaz.",
    ),
]

CONFIG = types.GenerateContentConfig(
    system_instruction=SYSTEM_PROMPT,
    tools=[types.Tool(function_declarations=DECLARATIONS)],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)


class RunLog:
    """Upisuje događaje u logs/run_<vreme>.jsonl i sabira tokene."""

    def __init__(self,scenario):
        LOG_DIR.mkdir(exist_ok=True)
        self.path = LOG_DIR / f"run_{scenario}_{datetime.now():%Y%m%d_%H%M%S}.jsonl"
        self.t0 = time.time()
        self.prompt_tokens = 0
        self.output_tokens = 0
        self.total_tokens = 0
        self.retries = 0
        self.tool_errors = 0

    def write(self, event, **data):
        record = {"t": round(time.time() - self.t0, 2), "event": event, **data}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def add_usage(self, response):
        u = response.usage_metadata
        if u is None:
            return {}
        usage = {
            "prompt": u.prompt_token_count or 0,
            "output": u.candidates_token_count or 0,
            "total": u.total_token_count or 0,
        }
        self.prompt_tokens += usage["prompt"]
        self.output_tokens += usage["output"]
        self.total_tokens += usage["total"]
        return usage


def retry_delay(e, default):
    """Ako Google kaže 'retry in 27s', sačekaj toliko."""
    m = re.search(r"retry in ([\d.]+)s", str(e))
    return min(float(m.group(1)) + 1, 90) if m else default


def call_model(history, log):
    """Poziv modela uz ponovni pokušaj (backoff) za privremene greške."""
    for attempt in range(MAX_RETRIES):
        try:
            return client.models.generate_content(
                model=MODEL, contents=history, config=CONFIG
            )
        except errors.APIError as e:
            if e.code in (429, 500, 503,504) and attempt < MAX_RETRIES - 1:
                # wait = 2 ** attempt
                wait = retry_delay(e, 2 ** attempt) if e.code == 429 else 2 ** attempt
                log.retries += 1
                log.write("retry", code=e.code, wait_s=wait)
                print(f"  [API {e.code}, čekam {wait}s i pokušavam ponovo]")
                time.sleep(wait)
            else:
                log.write("api_error", code=e.code, status=e.status)
                raise


def execute_tool(name, args, log):
    """Izvrši alat; greške vrati modelu kao tekst, ne ruši program."""
    if name not in TOOLS:
        log.tool_errors += 1
        return f"Greška: nepoznat alat '{name}'"
    try:
        return TOOLS[name](**args)
    except Exception as e:
        log.tool_errors += 1
        return f"Greška: {type(e).__name__}: {e}"


def run_agent(task, scenario):
    log = RunLog(scenario)
    log.write("start", scenario=scenario, model=MODEL, task=task, max_steps=MAX_STEPS)

    history = [types.Content(role="user", parts=[types.Part.from_text(text=task)])]
    last_test_output = ""
    outcome = "max_steps"
    steps_done = 0

    for step in range(1, MAX_STEPS + 1):
        steps_done = step
        print(f"\n--- Korak {step} ---")
        response = call_model(history, log)
        usage = log.add_usage(response)
        model_content = response.candidates[0].content
        history.append(model_content)

        calls = [p.function_call for p in model_content.parts if p.function_call]
        log.write("model", step=step, usage=usage, tool_calls=[c.name for c in calls])

        if not calls:
            text = "".join(p.text for p in model_content.parts if p.text)
            print("Agent:", text)
            log.write("final_answer", step=step, text=text)
            outcome = "finished"
            break

        result_parts = []
        for call in calls:
            args = dict(call.args)
            print(f"Alat: {call.name}({args})")
            result = execute_tool(call.name, args, log)
            print(f"  -> {str(result)[:200]}")
            log.write("tool", step=step, name=call.name, args=args,
                      result=str(result)[:1000])
            if call.name == "run_tests":
                last_test_output = str(result)
            result_parts.append(
                types.Part.from_function_response(
                    name=call.name, response={"result": result}
                )
            )
        history.append(types.Content(role="user", parts=result_parts))
    else:
        print(f"\nPrekinuto: dostignut limit od {MAX_STEPS} koraka.")

    tests_green = ("passed" in last_test_output) and ("failed" not in last_test_output)
    summary = {
        "scenario": scenario,
        "model": MODEL,
        "outcome": outcome,
        "tests_green": tests_green,
        "steps": steps_done,
        "duration_s": round(time.time() - log.t0, 1),
        "prompt_tokens": log.prompt_tokens,
        "output_tokens": log.output_tokens,
        "total_tokens": log.total_tokens,
        "retries": log.retries,
        "tool_errors": log.tool_errors,
    }
    log.write("summary", **summary)

    print("\n=== Rezime ===")
    for k, v in summary.items():
        print(f"{k}: {v}")
    print(f"Log: {log.path}")


if __name__ == "__main__":
    scenario = sys.argv[1] if len(sys.argv) > 1 else "add_bug"
    path = scenario_dir(scenario)
    if not path.is_dir():
        sys.exit(f"Nepoznat scenario: {scenario}")
    set_sandbox(path)
    run_agent(TASK, scenario)