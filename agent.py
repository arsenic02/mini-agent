import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from tools import TOOLS

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
MAX_STEPS = 12
MAX_RETRIES = 4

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

# --- Deklaracije alata: ovo model "vidi" ---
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


def call_model(history):
    """Poziv modela uz ponovni pokušaj (backoff) za privremene greške."""
    for attempt in range(MAX_RETRIES):
        try:
            return client.models.generate_content(
                model=MODEL, contents=history, config=CONFIG
            )
        except errors.APIError as e:
            if e.code in (429, 500, 503) and attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                print(f"  [API {e.code}, čekam {wait}s i pokušavam ponovo]")
                time.sleep(wait)
            else:
                raise


def execute_tool(name, args):
    """Izvrši alat; greške vrati modelu kao tekst, ne ruši program."""
    if name not in TOOLS:
        return f"Greška: nepoznat alat '{name}'"
    try:
        return TOOLS[name](**args)
    except Exception as e:
        return f"Greška: {type(e).__name__}: {e}"


def run_agent(task):
    history = [types.Content(role="user", parts=[types.Part.from_text(text=task)])]

    for step in range(1, MAX_STEPS + 1):
        print(f"\n--- Korak {step} ---")
        response = call_model(history)
        model_content = response.candidates[0].content
        history.append(model_content)  # čuvamo odgovor modela onakav kakav jeste

        calls = [p.function_call for p in model_content.parts if p.function_call]

        if not calls:  # nema poziva alata -> model je završio
            text = "".join(p.text for p in model_content.parts if p.text)
            print("Agent:", text)
            return

        result_parts = []
        for call in calls:
            args = dict(call.args)
            print(f"Alat: {call.name}({args})")
            result = execute_tool(call.name, args)
            print(f"  -> {str(result)[:200]}")
            result_parts.append(
                types.Part.from_function_response(
                    name=call.name, response={"result": result}
                )
            )
        history.append(types.Content(role="user", parts=result_parts))

    print(f"\nPrekinuto: dostignut limit od {MAX_STEPS} koraka.")


if __name__ == "__main__":
    run_agent("Jedan test u projektu pada. Pronađi uzrok i popravi ga.")