TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "query_sales_db",
            "description": "Exécute une requête SQL SELECT sur la table sales pour répondre à une question sur les ventes",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql_query": {
                        "type": "string",
                        "description": "Requête SQL SQLite valide, SELECT uniquement",
                    }
                },
                "required": ["sql_query"],
            },
        },
    }
]

SCHEMA_DESCRIPTION = """
Table: sales
- id (INTEGER)
- product_name (TEXT): Laptop, Phone, T-Shirt, Jeans, Coffee, Tea
- category (TEXT): Electronics, Clothing, Food
- quantity (INTEGER)
- unit_price (REAL)
- sale_date (DATE, format YYYY-MM-DD, entre 2026-01-01 et 2026-09-30)
- region (TEXT): North, South, East, West
Le chiffre d'affaires = quantity * unit_price.
"""