from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.process_data import AudioProcessor
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

AudioProcessor = AudioProcessor()
app.include_router(AudioProcessor.router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
