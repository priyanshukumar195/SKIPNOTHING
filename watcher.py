
import time
import queue
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pypdf import PdfReader
# Import our GUI architecture from app.py
from app import FileOrganizerApp

# Initialize a thread-safe, global communication queue
file_event_queue = queue.Queue()

class ThreadSafeWatchHandler(FileSystemEventHandler):
    """
    Producer Component: Monitors system events, dynamically extracts data 
    from either TXT or multi-page PDF files, and packages it for the UI thread.
    """
    def on_created(self, event):
        if event.is_directory:
            return

        file_path = Path(event.src_path)
        suffix = file_path.suffix.lower()
        
        # 1. New Traffic Filter: Check if it's an allowed format
        if suffix not in [".txt", ".pdf"]:
            return

        # Give the operating system a moment to finish writing the file
        time.sleep(1.0) 
        print(f"\n[Producer Thread] Detected valid file: {file_path.name}")
        
        extracted_content = ""

        # 2. Dynamic Route Execution
        try:
            if suffix == ".txt":
                # Handle standard text file extraction (with encoding protection)
                with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
                    extracted_content = file.read(1000)
                    
            elif suffix == ".pdf":
                # Handle binary PDF document extraction over multiple pages
                reader = PdfReader(file_path)
                total_pages = len(reader.pages)
                
                if total_pages > 0:
                    text_chunks = []
                    # Read up to the first 3 pages to bypass generic title slides
                    pages_to_scan = min(3, total_pages)
                    
                    for page_num in range(pages_to_scan):
                        page_text = reader.pages[page_num].extract_text()
                        if page_text:
                            text_chunks.append(page_text)
                    
                    # Combine pages and slice a healthy chunk for Gemini
                    combined_text = "\n".join(text_chunks)
                    extracted_content = combined_text[:1200].strip()
                    
                    # Safety check for scanned image PDFs (which return empty text)
                    if not extracted_content:
                        extracted_content = f"[Scanned Document/Image PDF] File Name: {file_path.name}"
                else:
                    extracted_content = "Empty PDF document detected."

        except Exception as e:
            extracted_content = f"System Error reading extraction data: {str(e)}"

        # 3. Ship it out to the Queue Pipeline
        payload = {
            "path": str(file_path),
            "preview": extracted_content
        }
        file_event_queue.put(payload)
        print(f"[Producer Thread] {suffix.upper()} payload queued successfully.")

if __name__ == "__main__":
    TARGET_DOWNLOADS_FOLDER = Path("./TestDownloads")
    TARGET_DOWNLOADS_FOLDER.mkdir(exist_ok=True)

    # Boot up the background file monitoring system
    event_handler = ThreadSafeWatchHandler()
    observer = Observer()
    observer.schedule(event_handler, path=str(TARGET_DOWNLOADS_FOLDER), recursive=False)
    observer.start()
    
    print(f"=== System Background Watcher Engaged ===")
    print(f"Monitoring Directory: {TARGET_DOWNLOADS_FOLDER.resolve()}")
    print("Drop a '.txt' or '.pdf' file inside to test. Press Ctrl+C in terminal to stop.")

    try:
        # Consumer Component: The Main Thread stays here and processes the queue
        while True:
            try:
                # Check the queue for new files (blocks for 0.5 seconds max per loop)
                payload = file_event_queue.get(timeout=0.5)
                
                print("[Main UI Thread] Payload received! Launching window safely...")
                # Launch the GUI explicitly on the Main Thread where it belongs
                app = FileOrganizerApp(
                    file_path=payload["path"], 
                    preview_text=payload["preview"]
                )
                app.mainloop()
                app.destroy()
                print("[Main UI Thread] Window closed. Resuming background standby state...")
                
            except queue.Empty:
                continue
                
    except KeyboardInterrupt:
        print("\nStopping background file watcher service gracefully...")
        observer.stop()
    
    observer.join()