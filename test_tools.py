import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MODEL = "gemini-3.5-flash-lite"

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=20000),
)

read_file_decl = types.FunctionDeclaration(
    name="read_file",
    description="Pročitaj sadržaj fajla na zadatoj putanji.",
    parameters={
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Putanja do fajla"},
        },
        "required": ["path"],
    },
)

response = client.models.generate_content(
    model=MODEL,
    contents="Pročitaj fajl main.py i reci mi šta radi.",
    config=types.GenerateContentConfig(
        tools=[types.Tool(function_declarations=[read_file_decl])],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    ),
)

for part in response.candidates[0].content.parts:
    if part.function_call:
        print("Poziv alata:", part.function_call.name, dict(part.function_call.args))
    elif part.text:
        print("Tekst:", part.text)