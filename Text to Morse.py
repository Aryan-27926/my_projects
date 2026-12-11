
"""
Text -> Morse code converter (text + sound)

Timing follows the international standard (ITU-R M.1677-1):
    dit (.)                   = 1 unit of tone
    dah (-)                   = 3 units of tone
    gap between dits/dahs     = 1 unit of silence   (inside one character)
    gap between characters    = 3 units of silence
    gap between words         = 7 units of silence

Speed is in words per minute (WPM) using the standard word "PARIS"
(exactly 50 units), so:   1 unit = 1.2 / WPM seconds
    3 WPM  -> 400 ms per unit
    20 WPM ->  60 ms per unit
    40 WPM ->  30 ms per unit

Characters that have no Morse equivalent are silently ignored.

Usage:
    python morse.py                          -> interactive mode
    python morse.py "Hello World"            -> show morse + play sound (15 WPM)
    python morse.py "SOS" --wpm 8            -> slower
    python morse.py "SOS" --save sos.wav     -> also save a WAV file
    python morse.py --file message.txt --no-play
"""

import argparse
import array
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave

# --------------------------------------------------------------------------
# Morse table
# --------------------------------------------------------------------------
MORSE = {
    # Letters
    "A": ".-",    "B": "-...",  "C": "-.-.",  "D": "-..",   "E": ".",
    "F": "..-.",  "G": "--.",   "H": "....",  "I": "..",    "J": ".---",
    "K": "-.-",   "L": ".-..",  "M": "--",    "N": "-.",    "O": "---",
    "P": ".--.",  "Q": "--.-",  "R": ".-.",   "S": "...",   "T": "-",
    "U": "..-",   "V": "...-",  "W": ".--",   "X": "-..-",  "Y": "-.--",
    "Z": "--..",
    # Digits
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
    # Punctuation
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "'": ".----.",
    "!": "-.-.--", "/": "-..-.",  "(": "-.--.",  ")": "-.--.-",
    "&": ".-...",  ":": "---...", ";": "-.-.-.", "=": "-...-",
    "+": ".-.-.",  "-": "-....-", "_": "..--.-", '"': ".-..-.",
    "$": "...-..-", "@": ".--.-.",
}

MIN_WPM = 3
MAX_WPM = 40
SAMPLE_RATE = 44100


# --------------------------------------------------------------------------
# Text -> Morse
# --------------------------------------------------------------------------
def text_to_morse_words(text):
    """
    Convert text into a list of words; each word is a list of Morse codes
    (one per character). Unconvertible characters are dropped silently.
    """
    words = []
    for raw_word in text.upper().split():       # split() handles spaces/newlines/tabs
        codes = [MORSE[ch] for ch in raw_word if ch in MORSE]
        if codes:                               # skip words that had nothing convertible
            words.append(codes)
    return words


def morse_to_string(words):
    """Letters separated by a space, words separated by ' / '."""
    return " / ".join(" ".join(word) for word in words)


# --------------------------------------------------------------------------
# Morse -> Audio
# --------------------------------------------------------------------------
def build_audio(words, wpm, freq=700, volume=0.6):
    """Return 16-bit mono PCM samples (array('h')) for the given Morse words."""
    unit_samples = max(1, round(SAMPLE_RATE * 1.2 / wpm))

    def tone(units):
        n = unit_samples * units
        ramp = min(int(0.005 * SAMPLE_RATE), n // 4)   # 5 ms fade in/out, no clicks
        amp = volume * 32767
        buf = array.array("h")
        for i in range(n):
            env = 1.0
            if i < ramp:
                env = 0.5 * (1 - math.cos(math.pi * i / ramp))
            elif i >= n - ramp:
                env = 0.5 * (1 - math.cos(math.pi * (n - 1 - i) / ramp))
            buf.append(int(amp * env * math.sin(2 * math.pi * freq * i / SAMPLE_RATE)))
        return buf

    def silence(units):
        return array.array("h", bytes(2 * unit_samples * units))

    dit, dah = tone(1), tone(3)
    gap_element, gap_letter, gap_word = silence(1), silence(3), silence(7)

    out = array.array("h")
    out.extend(array.array("h", bytes(2 * int(0.1 * SAMPLE_RATE))))   # short lead-in

    for w, word in enumerate(words):
        for c, code in enumerate(word):
            for e, symbol in enumerate(code):
                out.extend(dit if symbol == "." else dah)
                if e < len(code) - 1:
                    out.extend(gap_element)        # 1 unit between dits/dahs
            if c < len(word) - 1:
                out.extend(gap_letter)             # 3 units between letters
        if w < len(words) - 1:
            out.extend(gap_word)                   # 7 units between words

    out.extend(array.array("h", bytes(2 * int(0.1 * SAMPLE_RATE))))   # short tail
    return out


def save_wav(samples, path):
    if sys.byteorder == "big":
        samples = array.array("h", samples)
        samples.byteswap()
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(samples.tobytes())


def play_wav(path):
    """Play a WAV file using whatever the OS provides. Returns True if played."""
    try:
        if sys.platform.startswith("win"):
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME)
            return True
        if sys.platform == "darwin":
            subprocess.run(["afplay", path], check=True)
            return True
        for player, args in (
            ("paplay", []),
            ("aplay", ["-q"]),
            ("play", ["-q"]),
            ("ffplay", ["-nodisp", "-autoexit", "-loglevel", "quiet"]),
        ):
            if shutil.which(player):
                subprocess.run([player, *args, path], check=True)
                return True
    except (OSError, subprocess.SubprocessError, RuntimeError):
        pass
    return False


def play_samples(samples):
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        save_wav(samples, path)
        return play_wav(path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


# --------------------------------------------------------------------------
# Command-line / interactive handling
# --------------------------------------------------------------------------
def wpm_value(text):
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not a number")
    if not MIN_WPM <= value <= MAX_WPM:
        raise argparse.ArgumentTypeError(
            f"speed must be between {MIN_WPM} and {MAX_WPM} WPM")
    return value


def run_once(text, wpm, freq, play=True, save_path=None):
    words = text_to_morse_words(text)
    if not words:
        print("Nothing to convert (no characters with a Morse equivalent).")
        return
    print(morse_to_string(words))
    if play or save_path:
        samples = build_audio(words, wpm, freq)
        if save_path:
            save_wav(samples, save_path)
            print(f"Saved audio to {save_path}")
        if play and not play_samples(samples):
            print("(Could not play sound on this system. Use --save to make a WAV file.)")


def interactive():
    print("=== Text -> Morse Code ===")
    print(f"Speed range: {MIN_WPM}-{MAX_WPM} WPM. Press Enter on an empty line to quit.\n")
    wpm, freq = 15.0, 700
    while True:
        try:
            text = input("Text: ")
            if not text.strip():
                break
            answer = input(f"Speed in WPM [{wpm:g}]: ").strip()
            if answer:
                try:
                    wpm = wpm_value(answer)
                except argparse.ArgumentTypeError as err:
                    print(f"  {err}; keeping {wpm:g} WPM")
            save = input("Save as WAV file? (type a filename, or Enter to skip): ").strip()
            run_once(text, wpm, freq, play=True, save_path=save or None)
            print()
        except (EOFError, KeyboardInterrupt):
            print()
            break


def main():
    parser = argparse.ArgumentParser(description="Convert text to Morse code (text and sound).")
    parser.add_argument("text", nargs="*", help="text to convert (omit for interactive mode)")
    parser.add_argument("-f", "--file", help="read the text from a file")
    parser.add_argument("-w", "--wpm", type=wpm_value, default=15,
                        help=f"speed in words per minute, {MIN_WPM}-{MAX_WPM} (default 15)")
    parser.add_argument("--freq", type=int, default=700,
                        help="tone pitch in Hz (default 700)")
    parser.add_argument("-s", "--save", metavar="FILE.wav", help="save the audio to a WAV file")
    parser.add_argument("--no-play", action="store_true", help="don't play the sound")
    args = parser.parse_args()

    text = " ".join(args.text)
    if args.file:
        try:
            with open(args.file, "r", encoding="utf-8", errors="ignore") as fh:
                text += " " + fh.read()
        except OSError as err:
            print(f"Could not read file: {err}")
            return

    if not text.strip():
        interactive()
    else:
        run_once(text, args.wpm, args.freq, play=not args.no_play, save_path=args.save)


if __name__ == "__main__":
    main()