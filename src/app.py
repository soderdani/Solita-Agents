import uvicorn
from fastapi import FastAPI
from main import agent

app = FastAPI()


@app.get("/agent")
def run(message: str):
    answer = agent.run_agent(message)
    return {"response": answer}


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
