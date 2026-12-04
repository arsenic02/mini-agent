[English](README.en.md) | **Srpski**

# Mini-agent: kako radi kodni agent iznutra

Tutorijal za predmet Napredno softversko inženjerstvo, tema I-5.
Kodni agent od oko 200 linija u Pythonu koji sam pronalazi i popravlja test koji pada.

## Problem

Alati poput Claude Code-a ili Codex-a izgledaju kao "magija": zadaš zadatak, a agent sam čita fajlove, menja kod i pokreće testove. Kad ne znaš šta se dešava iznutra, teško je proceniti kada im se može verovati, zašto troše toliko tokena i gde greše.

Ovaj projekat pokazuje da u osnovi nema magije. Agent je:

**LLM + alati + petlja**

1. Model dobije zadatak i opis alata.
2. Model ne izvršava ništa, nego **traži** alat (ime i argumente). To je *tool / function calling*.
3. Moj kod izvrši alat i vrati rezultat modelu.
4. Model analizira rezultat i traži sledeći alat, sve dok testovi ne prođu ili dok se ne potroši limit koraka.

## Arhitektura

```
python agent.py <scenario>
        |
        v
  run_agent(): petlja (najviše 12 koraka)
        |
        |   istorija (zadatak + odgovori modela + rezultati alata)
        v
  [ Gemini model ] --traži alat--> execute_tool() --> tools.py
        ^                                   |
        |__________ rezultat alata _________|
        |
   model ne traži alat -> kraj, objašnjenje + rezime + log
```

### Četiri alata (`tools.py`)

| Alat | Šta radi |
|---|---|
| `list_files` | izlistava `.py` fajlove u projektu |
| `read_file` | čita fajl |
| `write_file` | upisuje fajl (zabranjeno za `test_*.py`) |
| `run_tests` | pokreće pytest i vraća izlaz |

### Zaštite (u kodu, ne u promptu)

- **Sandbox putanje:** `_safe_path` pretvara putanju u apsolutnu i odbija sve van foldera scenarija (npr. `../.env`).
- **Testovi su nedodirljivi:** `write_file` odbija pisanje u fajlove čije ime počinje sa `test_`, da agent ne bi "popravio" test umesto koda.
- **Greške alata su tekst za model:** izuzetak se hvata i vraća modelu, pa program ne puca, a model može da promeni pristup.
- **Limit koraka** (`MAX_STEPS = 12`) sprečava beskonačnu petlju.
- **Ponovni pokušaj** sa pauzom za privremene greške API-ja (429, 500, 503, 504), uz poštovanje `retryDelay` koji vraća Google.

Zaštite u promptu ("ne menjaj testove") su samo molba, pa su ključne zaštite implementirane u kodu i pokrivene testovima (`tests/test_tools.py`).

### Tri scenarija

| Scenario | Folder | Šta je pokvareno |
|---|---|---|
| `add_bug` | `sandbox/` | `add` oduzima umesto da sabira |
| `empty_list` | `scenarios/empty_list/` | `average([])` baca `ZeroDivisionError`; zahtev (vrati 0) postoji samo u testu |
| `two_files` | `scenarios/two_files/` | dve nezavisne greške u dva fajla (`percent`, `discount`), tri testa padaju |
