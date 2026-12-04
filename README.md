**Srpski** | [English](README.en.md)

# Mini-agent: kako radi kodni agent iznutra

Tutorijal za predmet Napredno softversko inženjerstvo, tema **I-5: Kako radi kodni agent iznutra: napravite svog mini-agenta**.

Kodni agent od oko 200 linija u Pythonu koji sam pronalazi i popravlja test koji pada.

## Sadržaj

1. [Zadatak](#zadatak)
2. [Praktični deo](#praktični-deo)
3. [Literatura](#literatura)
4. [Preduslovi i troškovi](#preduslovi-i-troškovi)
5. [Problem](#problem)
6. [Arhitektura](#arhitektura)
7. [Struktura repozitorijuma](#struktura-repozitorijuma) *(TODO)*
8. [Pokretanje](#pokretanje) *(TODO)*
9. [Rezultati](#rezultati) *(TODO)*
10. [Ograničenja](#ograničenja)
11. [Upotreba AI-ja](#upotreba-ai-ja)

## Zadatak

Pokazati da je agent „LLM + alati + petlja": model poziva alate (čitanje fajla, izmena, pokretanje testa), analizira rezultat i ponavlja. Objasniti pozivanje alata (tool / function calling).

## Praktični deo

U Pythonu ili TypeScriptu napisati mini-agenta od ~200 linija sa 3–4 alata koji može da popravi test koji pada u malom projektu. Model pokretati lokalno (Ollama) ili preko besplatnog API nivoa.

**Šta je urađeno:** mini-agent u Pythonu sa 4 alata (`list_files`, `read_file`, `write_file`, `run_tests`) koji preko besplatnog Gemini API nivoa popravlja test koji pada u tri različita scenarija.

## Literatura

- https://www.anthropic.com/engineering/building-effective-agents
- https://www.anthropic.com/engineering/writing-tools-for-agents
- A. Osmani, *Beyond Vibe Coding* (O'Reilly, 2025), pogl. 10
- https://docs.ollama.com

## Preduslovi i troškovi

*Datum provere uslova: 4. 12. 2026.*

| Stavka | Šta je potrebno |
|---|---|
| Nalog | Besplatan Google nalog i API ključ iz Google AI Studio |
| Model | `gemini-3.5-flash-lite` (glavni), `gemini-3.1-flash-lite` (poređenje) |
| Hardver | Običan laptop, 8 GB RAM-a je dovoljno (model radi u oblaku, lokalno se izvršava samo Python skripta) |
| Softver | Python, git; biblioteke iz `requirements.txt` |
| Procenjeni trošak | 0 USD |

**Napomene o besplatnom nivou (stanje na dan provere):**

- Limit je 15 zahteva u minuti po modelu. Jedno pokretanje agenta šalje po jedan zahtev na svaki korak, pa je u skripti za merenje između pokretanja pauza od 40 s.
- Nazivi i dostupnost modela se brzo menjaju: `gemini-2.5-flash` je vratio 404 za nove korisnike, a `gemini-3.5-flash` je 28. 11. 2026. vraćao 503, 504 i 429.
- Lokalno pokretanje modela (Ollama) sa pozivanjem alata traži ≥ 16 GB RAM-a. Nije korišćeno.

Ključ se čuva u `.env` fajlu koji je u `.gitignore` i nikad se ne šalje u repozitorijum.

## Problem

Kodni agenti (Claude Code, Codex, Copilot agent mode) danas sami čitaju fajlove, menjaju kod i pokreću testove. Ko ih koristi, a ne zna kako rade, teško može da proceni kada im se sme verovati, zašto troše toliko tokena i zašto ponekad pogreše.

Ovaj projekat razjašnjava šta se dešava ispod haube tako što se agent pravi od nule. Pokazuje se da je agent jednostavna konstrukcija:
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
- **Testovi su nedodirljivi:** `write_file` odbija pisanje u fajlove čije ime počinje sa `test_`, da agent ne bi „popravio" test umesto koda.
- **Greške alata su tekst za model:** izuzetak se hvata i vraća modelu, pa program ne puca, a model može da promeni pristup.
- **Limit koraka** (`MAX_STEPS = 12`) sprečava beskonačnu petlju.
- **Ponovni pokušaj** sa pauzom za privremene greške API-ja (429, 500, 503, 504), uz poštovanje `retryDelay` koji vraća Google.

Zaštite u promptu („ne menjaj testove") su samo molba, pa su ključne zaštite implementirane u kodu i pokrivene testovima (`tests/test_tools.py`).

### Tri scenarija

| Scenario | Folder | Šta je pokvareno |
|---|---|---|
| `add_bug` | `sandbox/` | `add` oduzima umesto da sabira |
| `empty_list` | `scenarios/empty_list/` | `average([])` baca `ZeroDivisionError`; zahtev (vrati 0) postoji samo u testu |
| `two_files` | `scenarios/two_files/` | dve nezavisne greške u dva fajla (`percent`, `discount`), tri testa padaju |

## Struktura repozitorijuma

*TODO: spisak foldera i fajlova sa po jednom rečenicom.*

## Pokretanje

*TODO: instalacija, `.env`, pokretanje agenta, testova i benchmarka.*

## Rezultati

*TODO: tabele za oba modela, poređenje sa komentarima i bez njih.*

## Ograničenja

- **Laki zadaci:** sva tri scenarija prolaze u svim pokretanjima, pa merenje pokazuje da su zadaci jednostavni za ovaj model, a ne da je agent robustan.
- **Mali uzorak:** po 3 pokretanja po scenariju i modelu.
- **Zaštita testova gleda samo ime fajla:** agent bi teoretski mogao da vara u kodu (npr. da vrati tvrdo upisan rezultat za ulaz iz testa), ili da dira `conftest.py` odnosno `pytest.ini`. Konačna provera ostaje pregled izmena (`git diff`) od strane čoveka.
- **Nije pravi sandbox:** `run_tests` izvršava kod iz foldera scenarija na računaru. Ograničenje putanja nije izolacija kontejnera.
- **Gruba provera uspeha:** `tests_green` se računa iz teksta izlaza pytest-a (da sadrži „passed", a ne „failed").
- **Nestabilan besplatni API:** privremene greške (503, 504, 429) i izmena naziva modela; `gemini-3.5-flash` je 28. 11. 2026. bio neupotrebljiv. Trajanje pokretanja zavisi od opterećenja, pa su koraci i tokeni pouzdanija mera.
- **Samo jedan provajder:** agent koristi biblioteku `google-genai`, bez podrške za Ollama i OpenRouter. Lokalni model nije isproban.
- **Nema pamćenja između pokretanja,** a ceo razgovor se šalje u svakom koraku, zbog čega tokeni rastu sa brojem koraka.

## Upotreba AI-ja

Za izradu je korišćen **Claude** (Anthropic) kao asistent, za:

- savete o strukturi projekta i redosledu rada,
- predloge koda (agent, alati, testovi, skripta za merenje, logovanje),
- pomoć pri otklanjanju grešaka (npr. nazivi modela, ograničenja API-ja, Git problemi),
- objašnjenja koda i pomoć pri pisanju ovog README-a.

Sav kod i tekst koji predajem sam pročitao i razumem, a izmene sam proveravao pokretanjem testova i merenja.
