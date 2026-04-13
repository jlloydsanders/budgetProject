from app.ingestion.teller import run_sync
import uvicorn

if __name__ == "__main__":
    #run_sync()
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)