import os
from openai import OpenAI
from dotenv import load_dotenv
from agents import Agent
from tool import tool
import numpy as np

load_dotenv()

API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("MODEL")

client = OpenAI(api_key=API_KEY)

instructions = """
You are a helpful Solita Agent.                                                                                                    
  Always use the search_facts tool when answering questions about facts or context.                                               
  Never answer from memory alone — search first.
"""

solita_information = [
    "Solita was founded in 1996 in Finland.",
    "Solita is headquartered in Tampere, Finland.",
    "Solita is a digital transformation company combining technology, data, and human insight.",
    "Solita has over 2000 employees.",
    "Solita operates in Finland, Sweden, Denmark, Norway, Belgium, Poland, Switzerland, Germany, and the UK.",
    "Solita's services span strategic consulting, service design, software development, AI and analytics, and cloud and integration services.",
    "Solita works with both private companies and the public sector.",
    "Solita's culture is built on caring and a high degree of autonomy.",
    "Solita serves clients in regulated markets, critical systems, and complex integrations.",
    "Apax Digital has invested in Solita.",
]


def embed_text(text: str) -> np.ndarray:
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text,
    )
    return np.array(response.data[0].embedding)


VECTOR_EMBEDDINGS = [(info, embed_text(info)) for info in solita_information]


def cosine_search(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


@tool
def search_facts(query: str) -> str:
    """Use this tool to search for up-to-date context information."""

    rewrite_statement = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "Your role is to rewrite the provided query into a statement. Reason: The query will be run against a vector database, for optimization we rewrite the question to a statement.",
            },
            {"role": "user", "content": query},
        ],
    )

    query_embedding = embed_text(rewrite_statement.choices[0].message.content)

    best_info, best_score = max(
        (
            (info, cosine_search(query_embedding, embedding))
            for info, embedding in VECTOR_EMBEDDINGS
        ),
        key=lambda pair: pair[1],
    )
    return best_info if best_score > 0.5 else "No relevant information found."


@tool
def get_company_info() -> str:
    """Use this tool to get a general description of Solita."""

    return "Solita is a digital transformation company founded in 1996, headquartered in Tampere, Finland, with over 2000 employees across Europe."


agent = Agent(
    name="Solita Agent",
    instructions=instructions,
    client=client,
    model=MODEL,
    tool_schemas=[search_facts.schema, get_company_info.schema],
    tool_registry={
        "search_facts": search_facts,
        "get_company_info": get_company_info,
    },
)


if __name__ == "__main__":

    running = True
    while running:
        prompt = str(input("USER > "))
        if prompt.lower() in {"exit", "quit"}:
            running = False
            continue
        answer = agent.run_agent(prompt)
        print(answer)
