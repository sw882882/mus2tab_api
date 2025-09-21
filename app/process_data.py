from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from seperate_audio import separate
from track_to_midi import get_midi_from_audio_crepe
from midi_to_pdf import midi_to_tab_with_tuttut, ascii_tab_to_pdf
import os
import io

SEPERATE_AUDIO_IN = "./seperate_audio_in"
SEPERATE_AUDIO_OUT = "seperated_audio_out"

class AudioProcessor:
    def __init__(self):
        self.router = APIRouter()
        self.router.add_api_route(
            "/process_audio", self.process_audio, methods=["POST"]
        )

    async def process_audio(self, file: bytes):
        if not file or file.content_type != "audio/mpeg":
            raise HTTPException(status_code=400, detail="No mp3 file provided")
        # NOTE: make seperate_audio_dir the directory for the function
        # take mp3 input and put in the directory and call separate function
        file_path = os.path.join(SEPERATE_AUDIO_IN, file.filename)
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        separate(
            input_path=SEPERATE_AUDIO_IN,
            output_path=SEPERATE_AUDIO_OUT,
            model="htdemucs_6s",
            two_stems="guitar"
        )

        midi = get_midi_from_audio_crepe(
            audio_file_path=os.path.join(*[SEPERATE_AUDIO_OUT, "htdemucs_6s", file.filename, "guitar.mp3"]),
            min_note_length=0.1,
            merge_tolerance=0.05,
            model_size="full",
            hop_length=512
        )
        
        os.remove(file_path)
        os.remove(os.path.join(*[SEPERATE_AUDIO_OUT, "htdemucs_6s", file.filename, "guitar.mp3"]))

        tab_str = midi_to_tab_with_tuttut(
            midi=midi,
            to_file=None
        )
        pdf_bytes = ascii_tab_to_pdf(
            ascii_tab=tab_str,
            output_path=None,
            font_size=12,
            line_spacing=14
        )
 
        return StreamingResponse(pdf_bytes, media_type="application/pdf", headers={
            "Content-Disposition": "attachment; filename=transcription.pdf"
        })