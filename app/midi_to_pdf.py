import pretty_midi
from tuttut.logic.tab import Tab
from tuttut.logic.theory import Tuning
from pathlib import Path
import os

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO


def midi_to_tab_with_tuttut(midi: pretty_midi.PrettyMIDI or str,
                            tuning: Tuning = None,
                            weights: dict = None,
                            to_file: str = None) -> str:
    """
    Convert a MIDI object into guitar tablature using Tuttut.

    Args:
        midi: A PrettyMIDI object.
        tuning: Tuttut Tuning object (default = standard tuning).
        weights: Dict of difficulty weights for Tuttut's algorithm.
        to_file: Optional path to save ASCII tablature output.

    Returns:
        Tab as 6 lines of ASCII string.
    """
    if not isinstance(midi, pretty_midi.PrettyMIDI):
        raise ValueError("The 'midi' argument must be a pretty_midi.PrettyMIDI object.")

    if tuning is None:
        tuning = Tuning()

    if weights is None:
        weights = {'b': 1, 'height': 1, 'length': 1, 'n_changed_strings': 1}

    # Generate the tablature using Tuttut
    tab = Tab("midi_tab", tuning, midi, weights=weights)
    tab.to_ascii()

    # get ascii from tab/midi_tab.txt
    with open("./tabs/midi_tab.txt", "r") as f:
        ascii_tab = f.read()
    os.remove("./tabs/midi_tab.txt")

    # Optionally save the ASCII tab to a file
    if to_file:
        with open(to_file, "w") as f:
            f.write(ascii_tab)

    return ascii_tab


def ascii_tab_to_pdf(ascii_tab: str, output_path: str, font_size: int = 12, line_spacing: int = 14):
    """
    Convert a 6-line ASCII tab string into a readable PDF.

    Args:
        ascii_tab: ASCII tab text from Tuttut (6 lines).
        output_path: Path to save the PDF.
        font_size: Font size for tab text.
        line_spacing: Space between tab lines in points.

    Returns:
        BytesIO containing PDF data.
    """
    pdf_buffer = BytesIO() 
    c = canvas.Canvas(pdf_buffer, pagesize=letter)
    width, height = letter

    # Split the ASCII tab into lines and handle multi-page if needed
    lines = [line.rstrip() for line in ascii_tab.splitlines() if line.strip()]
    
    if len(lines) != 6:
        raise ValueError("Expected 6 lines of ASCII tab (EADGBE strings).")

    # Starting coords
    x = 50
    y = height - 50  # start near top

    max_chars_per_line = 100  # adjust as needed
    num_cols = max(len(line) for line in lines)
    col_start = 0

    while col_start < num_cols:
        col_end = min(col_start + max_chars_per_line, num_cols)
        # draw the 6 strings
        for i, line in enumerate(lines):
            segment = line[col_start:col_end]
            c.setFont("Courier", font_size)
            c.drawString(x, y - i * line_spacing, segment)
        y -= 6 * line_spacing + 20  # space between blocks
        if y < 50:
            c.showPage()
            y = height - 50
        col_start = col_end

    c.save()
    pdf_buffer.seek(0)
   
    if output_path:
        with open(output_path, "wb") as f:
            f.write(pdf_buffer.getvalue())
        pdf_buffer.seek(0)
    
    return pdf_buffer