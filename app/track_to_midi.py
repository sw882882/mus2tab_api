from pathlib import Path
import soundfile as sf
import torch
import torchcrepe
import librosa
import numpy as np
import pretty_midi
from scipy.signal import medfilt

# most scuff part, needs more tuning
def get_midi_from_audio_crepe(audio_file_path: str, instrument_program: int = 24,
                                  min_note_length: float = 0.1, merge_tolerance: float = 0.05,
                                  model_size: str = "full", hop_length: int = 512):
    """
    Transcribes an audio file to MIDI using CREPE with GPU acceleration if available.

    Args:
        audio_file_path: Path to the audio file.
        instrument_program: MIDI program number (default=24 for Acoustic Guitar).
        min_note_length: Minimum note duration to consider, in seconds.
        merge_tolerance: Maximum gap between notes of the same pitch to merge, in seconds.
        model_size: CREPE model size ('tiny', 'small', 'medium', 'large', 'full').
        hop_length: Number of samples between pitch estimations.

    Returns:
        A PrettyMIDI object containing the transcribed MIDI data.
    """
    # --- Step 1: Load audio ---
    y, sr = librosa.load(audio_file_path, sr=None)
    y_tensor = torch.tensor(y, dtype=torch.float32).unsqueeze(0)  # shape: (1, N)

    # --- Step 2: Set device ---
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    y_tensor = y_tensor.to(device)

    # --- Step 3: Track fundamental frequency using torchcrepe ---
    # CREPE predicts pitch in Hz and returns confidence
    pitch, confidence = torchcrepe.predict(
        y_tensor,
        sr,
        hop_length=hop_length,
        fmin=65.41,  # C2 lowest note on reasonable tunings
        fmax=1174.66, # D6 22nd fret on high E string
        model=model_size,
        batch_size=512,
        device=device,
        return_periodicity=True
    )

    pitch = pitch.squeeze().cpu().numpy()
    confidence = confidence.squeeze().cpu().numpy()

    # Filter out low-confidence frames
    pitch[confidence < 0.7] = np.nan

    # Convert to MIDI
    midi_notes = librosa.hz_to_midi(pitch)

    # --- Step 4: Smooth pitch contour ---
    midi_notes_smoothed = medfilt(midi_notes, kernel_size=5)

    # --- Step 5: Convert to MIDI events ---
    pm = pretty_midi.PrettyMIDI()
    instrument = pretty_midi.Instrument(program=instrument_program)

    frame_duration = hop_length / sr
    current_note = None
    start_time = None

    for i, note in enumerate(midi_notes_smoothed):
        time_point = i * frame_duration

        if np.isnan(note):
            if current_note is not None:
                if time_point - start_time >= min_note_length:
                    instrument.notes.append(
                        pretty_midi.Note(
                            velocity=100,
                            pitch=int(current_note),
                            start=start_time,
                            end=time_point
                        )
                    )
                current_note = None
                start_time = None
            continue

        note = int(round(note))

        if current_note is None:
            current_note = note
            start_time = time_point
        elif note != current_note:
            if time_point - start_time >= min_note_length:
                instrument.notes.append(
                    pretty_midi.Note(
                        velocity=100,
                        pitch=int(current_note),
                        start=start_time,
                        end=time_point
                    )
                )
            current_note = note
            start_time = time_point

    # Add last note if it exists
    if current_note is not None and (time_point - start_time) >= min_note_length:
        instrument.notes.append(
            pretty_midi.Note(
                velocity=100,
                pitch=int(current_note),
                start=start_time,
                end=time_point
            )
        )

    # Merge consecutive notes of same pitch
    merged_notes = []
    for note in instrument.notes:
        if merged_notes and note.pitch == merged_notes[-1].pitch and \
           note.start - merged_notes[-1].end <= merge_tolerance:
            merged_notes[-1].end = note.end
        else:
            merged_notes.append(note)
    instrument.notes = merged_notes

    pm.instruments.append(instrument)
    return pm