# Solita Agent

Ett tekniskt case som implementerar en AI-agent med verktyg, vektorsökning och ett REST-API. Agenten tar emot en prompt via HTTP, väljer själv vilket eller vilka verktyg den behöver, och returnerar ett svar.

---

## Åtaganden

- **Agent med tool-call-loop** -- agenten kör i en loop tills modellen beslutar sig för en respons.
- **Tool 1: Vektorsökning med embeddings** -- hårdkodade textstycken vektoriseras och sparas lokalt med `text-embedding-3-small` vid uppstart och söks med cosine-similarity.
- **Tool 2: Hardcoded** -- ett verktyg som returnerar ett hårdkodat textsvar om Solita.
- **REST-API** -- FastAPI exponerar agenten via ett GET-anrop.
- **Swagger** -- automatiskt tillgängligt på `/docs`.

---

## Walkthrough

### Agent-klassen

`Agent` samlar klientkonfiguration, modell, instruktioner, verktygsscheman och minne på ett ställe. Det gör att det är enkelt att instantiera flera agenter med olika roller utan att duplicera setup-kod.

### Tool-call-loopen

`run_agent` kör i en `while True`-loop. Om modellen returnerar ett eller flera verktygskall körs varje verktyg, resultaten läggs tillbaka i minnet och loopen fortsätter. Loopen bryts först när modellen ger ett textsvar utan verktygskall. Det möjliggör att agenten kan kedja ihop flera verktygskall i en enda runda utan att användaren behöver göra något.

### @tool-dekoratorn

`tool.py` skapar dekoratorn `@tool` som automatiskt genererar ett OpenAI-funktionsschema från typanteckningar och docstring. Det eliminerar den repetitiva manuella schemaskapelsen som annars krävs för varje verktyg och minskar risken för att schema och implementation glider ifrån varandra.

### Memory-klassen

`Memory` håller en lista av meddelanden i OpenAI-format. Listan byggs upp med systemprompten, användarens prompt, assistent-meddelanden och verktygsresultat i rätt ordning. Det är det minimiformat som krävs för att modellen ska ha kontext nog att kunna göra multi-step-toolcalls och multi-turn-konversationer.

### Rewriting i vektorsökningen

Innan `search_facts` bäddar in sökfrågan skickar den den först till modellen med instruktionen att skriva om frågan till ett påstående. Det är en optimering för vektorsökning: en inbäddad fråga och ett inbäddat svar hamnar ofta längre ifrån varandra i vektorrymden än ett påstående och ett svar gör. Kombinerat med tool-call-loopen innebär det att agenten kan prova en ny omformulering om ett sökresultat inte var tillräckligt relevant, utan att användaren behöver ingripa.

---

## Shortcuts och avgränsningar

- **Delad agent- och minnesinstans.** `agent` skapas en gång vid modulimport och delas mellan alla inkommande HTTP-anrop. Varje anrop lägger till i samma meddelandelista, vilket innebär att konversationshistorik läcker mellan användare och att minnet växer obegränsat. I en produktionsmiljö skulle varje anrop eller session behöva en egen instans, samt context management.
- **GET i stället för POST.** Prompten skickas som query-parameter, vilket är enkelt att testa men inte korrekt REST-design. Se avsnittet nedan.
- **Ingen autentisering eller rate limiting.** API:et är öppet.
- **Embeddings beräknas vid varje uppstart.** `VECTOR_EMBEDDINGS` byggs upp när modulen laddas, vilket gör tio API-anrop till OpenAI varje gång servern startas eller hot-reloadas.

---

## API-design: GET vs POST

Endpointen är implementerad som GET för att följa casets upplägg och för att göra endpointen enkel att testa direkt i webbläsaren och via Swagger.

I en riktig produktionslösning hade jag däremot valt POST. Agent-anropet är egentligen inte en ren läsoperation eftersom det både gör LLM-anrop, använder verktyg och ändrar state genom att skriva till minnet. Samma prompt kan dessutom ge olika svar mellan anrop.

GET fungerar här eftersom det gör caset snabbt att testa, men det kommer också med några nackdelar. Prompten hamnar i URL, vilket innebär att den kan loggas av webbservrar, proxies och sparas i webbläsarhistorik. Det finns också begränsningar kring URL-längd om prompten eller kontexten växer.

Så valet av GET är främst en praktisk genväg för enkel testbarhet och inte hur jag hade designat endpointen i en mer realistisk produktionstjänst.

---

## Kör projektet

**Krav:** En OpenAI API-nyckel.

```bash
pip install -r requirements.txt
```

Skapa en `.env` (Baserat på `.env.example`):

```
OPENAI_API_KEY=sk-...
MODEL=gpt-4o-mini
```

Starta servern:

```bash
cd src
python app.py
```

alternativt:

```bash
cd src
uvicorn app:app --reload
```

Swagger-dokumentationen finns på `http://localhost:8000/docs`.

Testa endpointen direkt:

```
http://localhost:8000/agent?message=Vad+gör+Solita
```

### Terminalloop

Vill du testa agenten utan att starta servern kan du köra `main.py` direkt. Det startar en interaktiv loop i terminalen där du skriver prompts och får svar direkt.

```bash
cd src
python main.py
```

```
USER > Vad är Solita?
Solita är ett digitalt transformationsbolag...
USER > exit
```

Skriv `exit` eller `quit` för att avsluta.
