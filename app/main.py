from fastapi import FastAPI
from app.process_data import AudioProcessor
import uvicorn

app = FastAPI()
AudioProcessor = AudioProcessor()
app.include_router(AudioProcessor.router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
