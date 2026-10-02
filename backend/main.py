from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from llm_service import get_sql_from_question, explain_result
from db_service import execute_query
from chart_service import auto_chart

app = FastAPI(title="SmartBI Assistant API")


class QuestionRequest(BaseModel):
    question: str


@app.post("/ask")
def ask_question(req: QuestionRequest):
    try:
        sql = get_sql_from_question(req.question)
        df = execute_query(sql)
        chart = auto_chart(df)
        explanation = explain_result(req.question, df.head(50).to_string(index=False))
    except Exception as e:
        raise HTTPException(400, str(e))

    return {
        "sql_generated": sql,
        "data": df.to_dict(orient="records"),
        "explanation": explanation,
        "chart": chart.to_json() if chart is not None else None,
    }


@app.get("/health")
def health():
    return {"status": "ok"}