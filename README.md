# SKIPNOTHING
Python desktop utility using Watchdog, PyPDF, CustomTkinter, and Gemini to monitor folders and suggest subject folders for incoming PDFs and text files.
# AI-Driven Academic File Organizer

A Python desktop utility that monitors a local directory in real time, extracts text from incoming `.txt` and multi-page `.pdf` files, and recommends target subject folders using semantic analysis.

## Architecture & Features
- **Background Event Watcher (`watcher.py`):** Uses the `Watchdog` API to monitor `./TestDownloads` in real time without continuous polling, passing extracted file previews through a thread-safe `queue.Queue()` to the main UI thread.
- **Multi-Format Text Extraction:** Reads `.txt` files and scans up to the first 3 pages of `.pdf` documents via `PyPDF` (with graceful handling for empty or scanned PDFs).
- **Semantic Folder Routing (`app.py`):** Uses the Google GenAI SDK (`gemini-2.5-flash`) to match document excerpts against existing folders or suggest a new subject folder, prioritizing the best match in the GUI dropdown.
- **Desktop GUI (`CustomTkinter`):** Displays an extracted content preview, an editable folder selector, and quick **Organize File** / **Ignore File** actions.
- **Resilient Execution:** Includes retry logic for API `503` congestion and safe fallback routing to `Unsorted Notes` if no API key is configured or an error occurs.

## Project Structure
```text
├── app.py       # CustomTkinter UI and Gemini-based folder routing logic
├── watcher.py   # Watchdog directory monitor, text extractor, and queue producer
└── README.md    # Project overview and usage instructions

Setup & Usage

1. Install dependencies:
pip install watchdog pypdf customtkinter google-genai

2. Set your Gemini API key:
- Windows (Command Prompt): set GEMINI_API_KEY=your_api_key_here
- Windows (PowerShell): $env:GEMINI_API_KEY="your_api_key_here"
- Linux / macOS: export GEMINI_API_KEY="your_api_key_here"
(If GEMINI_API_KEY is not set, the app still runs and defaults to Unsorted Notes.)

3. Run the background watcher:
python watcher.py
Running watcher.py automatically creates and monitors a ./TestDownloads folder in the project directory. Drop any .txt or .pdf file into ./TestDownloads to trigger the organizer window.
