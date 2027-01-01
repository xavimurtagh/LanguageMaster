# Tongue counter experiment

Can a program tell *pero* from *perro*? Result: `docs/SOUNDS.md`. Not part of the app; nothing here is imported by it.

Needs numpy, scipy, pyarrow, soundfile, onnxruntime, scikit-learn, kokoro-onnx, faster-whisper, pydantic-settings and ffmpeg. Set `TONGUE_WORK` to a folder outside
the repository (default `/tmp/tongue`) and put the models of `scripts/fetch_models.py` in its `m/` folder (the recogniser in `m/phoneme`). Then, in this order:

`download.sh`, `list_rows.py`, `extract.py 0 $TONGUE_WORK/full.pkl` (11 min on 4 cores), `window.py`, `english.py`, `tts.py`, `final.py` (the table), `extra.py` (English, noise, voices), `swap.py`, `pitch.py` (the count fitted to the pitch of the voice; also needs praat-parselmouth).

`count.py` is the counter; `ctc.py` finds the sound in the recording. Never commit recordings.
