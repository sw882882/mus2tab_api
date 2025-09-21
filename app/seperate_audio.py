from IPython.display import Audio
import io
import subprocess as sp
import sys
from pathlib import Path
from typing import Dict, Tuple, Optional, IO
import select
from pathlib import Path

# not the most pythonic way to do it but taken directly from docs
def separate(input_path: str, output_path: str, model: str = "htdemucs", 
             two_stems: Optional[str] = None, mp3: bool = True, 
             mp3_rate: int = 320, float32: bool = False, int24: bool = False):
    """
    Separate audio files into different stems using Demucs
    
    Args:
        input_path: Path to directory containing audio files
        output_path: Path where separated tracks will be saved
        model: Name of the Demucs model to use
        two_stems: If specified, only separate one stem (e.g., "vocals")
        mp3: Convert output to MP3 format
        mp3_rate: MP3 bitrate if mp3=True
        float32: Output as float32 WAV files
        int24: Output as int24 WAV files
    """
    
    def copy_process_streams(process: sp.Popen):
        def raw(stream: Optional[IO[bytes]]) -> IO[bytes]:
            if stream is None:
                return None
            if isinstance(stream, io.BufferedIOBase):
                stream = stream.raw
            return stream

        p_stdout, p_stderr = raw(process.stdout), raw(process.stderr)
        stream_by_fd = {
            p_stdout.fileno(): (p_stdout, sys.stdout),
            p_stderr.fileno(): (p_stderr, sys.stderr),
        }
        fds = list(stream_by_fd.keys())

        while fds:
            ready, _, _ = select.select(fds, [], [])
            for fd in ready:
                p_stream, std = stream_by_fd[fd]
                raw_buf = p_stream.read(2 ** 16)
                if not raw_buf:
                    fds.remove(fd)
                    continue
                buf = raw_buf.decode()
                std.write(buf)
                std.flush()

    extensions = ["mp3", "wav", "ogg", "flac"]
    audio_files = []
    for ext in extensions:
        audio_files.extend(Path(input_path).glob(f"*.{ext}"))
        audio_files.extend(Path(input_path).glob(f"*.{ext.upper()}"))
    
    if not audio_files:
        raise ValueError(f"No audio files found in {input_path} with supported extensions: {extensions}")

    cmd = [
        "python3", "-m", "demucs.separate",
        "-o", output_path,
        "-n", model
    ]

    if mp3:
        cmd += ["--mp3", f"--mp3-bitrate={mp3_rate}"]
    if float32:
        cmd += ["--float32"]
    if int24:
        cmd += ["--int24"]
    if two_stems:
        cmd += [f"--two-stems={two_stems}"]

    cmd.extend([str(f) for f in audio_files])

    # print("Separating files:")
    # print('\n'.join([str(f) for f in audio_files]))
    # print("With command:", " ".join(cmd))
    
    p = sp.Popen(cmd, stdout=sp.PIPE, stderr=sp.PIPE)
    copy_process_streams(p)
    p.wait()
    
    if p.returncode != 0:
        raise RuntimeError("Separation failed")