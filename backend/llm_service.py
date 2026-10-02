import os
import json
from dotenv import load_dotenv
from openai import AzureOpenAI
from functions_schema import TOOLS, SCHEMA_DESCRIPTION

load_dotenv()

client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_KEY"),
    api_version="2025-04-01-preview",
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
)
DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "smartbi-llm")


def get_sql_from_question(question: str) -> str:
    """Appel LLM #1 : function calling pour générer le SQL."""
    messages = [
        {"role": "system", "content": f"Tu es un expert SQL (dialecte SQLite). Schéma:\n{SCHEMA_DESCRIPTION}"},
        {"role": "user", "content": question},
    ]
    response = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )
    message = response.choices[0].message
    if message.tool_calls:
        args = json.loads(message.tool_calls[0].function.arguments)
        return args["sql_query"]
    raise ValueError("Je ne peux répondre qu'aux questions portant sur les données de ventes.")


def explain_result(question: str, data_summary: str) -> str:
    """Appel LLM #2 : reformulation du résultat en langage naturel."""
    system_prompt = (
        "Tu es un analyste BI. Génère une explication claire et concise (2-3 phrases), "
        "en langage naturel, avec un insight pertinent basé UNIQUEMENT sur les données fournies. "
        "Ne jamais inventer de chiffres qui ne sont pas dans le résultat. "
        "Réponds dans la langue de la question."
    )
    response = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Question: {question}\nRésultat:\n{data_summary}"},
        ],
    )
    return response.choices[0].message.content.strip()