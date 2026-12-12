
import customtkinter as ctk
import os
from pathlib import Path
# UPGRADE: Import the modern unified Google GenAI SDK
from google import genai
import time

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class FileOrganizerApp(ctk.CTk):
    """
    The Dynamic UI Coordinator. It now leverages Semantic Cloud AI
    to read context, scan disk folders, and dynamically prioritize routing layout.
    """
    def __init__(self, file_path: str, preview_text: str):
        super().__init__()

        self.file_path = Path(file_path)
        self.file_name = self.file_path.name

        # Window Configurations
        self.title("Academic File Organizer Engine")
        self.geometry("500x450")
        self.resizable(False, False)
        self.grid_columnconfigure(0, weight=1)
        
        # Bring window to the front when it appears over other apps
        self.attributes("-topmost", True)
        
        # --- Component 1: Header Banner ---
        self.header_label = ctk.CTkLabel(
            self, 
            text="New Academic File Detected!", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.header_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="ew")

        self.file_name_label = ctk.CTkLabel(
            self, 
            text=f"File: {self.file_name}", 
            font=ctk.CTkFont(size=13),
            text_color="gray"
        )
        self.file_name_label.grid(row=1, column=0, padx=20, pady=(0, 15), sticky="ew")

        # --- Component 2: Document Insight ---
        self.insight_label = ctk.CTkLabel(
            self, 
            text="Extracted Document Content Preview:", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.insight_label.grid(row=2, column=0, padx=20, pady=(5, 2), sticky="w")
        
        self.preview_box = ctk.CTkTextbox(self, height=100, width=460, activate_scrollbars=True, wrap="word")
        self.preview_box.grid(row=3, column=0, padx=20, pady=(0, 15), sticky="ew")
        
        self.preview_box.insert("0.0", preview_text)
        self.preview_box.configure(state="disabled") 

        # --- Component 3: Live Folder Discovery & AI Sorting ---
        self.folder_label = ctk.CTkLabel(
            self, 
            text="Target Subject Folder Assignment:", 
            font=ctk.CTkFont(size=12, weight="bold")
        )
        self.folder_label.grid(row=4, column=0, padx=20, pady=(5, 2), sticky="w")

        # 1. Dynamically read folders that physically exist inside TestDownloads right now
        self.base_dir = self.file_path.parent
        self.existing_folders = [d.name for d in self.base_dir.iterdir() if d.is_dir() and d.name != "Unsorted Notes"]
        
        # 2. Consult the AI brain to evaluate our document's subject context
        ai_decision = self.ask_ai_for_routing(preview_text, self.existing_folders)
        
        # 3. Apply custom sorting layout array based on your workflow specs
        dropdown_values = []
        default_selection = "Unsorted Notes"
        
        if ai_decision["status"] == "EXISTING":
            matched_folder = ai_decision["folder"]
            # Bubble the matched folder to the absolute top of the dropdown list
            dropdown_values = [matched_folder] + [f for f in self.existing_folders if f != matched_folder] + ["Unsorted Notes"]
            default_selection = matched_folder
            print(f"[AI Routing] Found concept match to existing folder. Prioritized: {matched_folder}")
            
        elif ai_decision["status"] == "NEW":
            new_suggested_folder = ai_decision["folder"]
            # Inject the newly suggested concept title at the very top of the list
            dropdown_values = [new_suggested_folder] + self.existing_folders + ["Unsorted Notes"]
            default_selection = new_suggested_folder
            print(f"[AI Routing] New domain concept detected. Suggesting folder creation: {new_suggested_folder}")
            
        else: # STATUS: NONE or unexpected API failures
            # Keep the layout completely unsorted and fallback safely
            dropdown_values = self.existing_folders + ["Unsorted Notes"]
            default_selection = "Unsorted Notes"
            print("[AI Routing] General data/no clear academic fit. Left list unsorted.")

        # 4. Bind the sorted data array directly into your dropdown interface widget
        self.folder_selector = ctk.CTkComboBox(self, width=460, values=dropdown_values)
        self.folder_selector.grid(row=5, column=0, padx=20, pady=(0, 25), sticky="ew")
        self.folder_selector.set(default_selection) 

        # --- Component 4: Action Layout ---
        self.button_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.button_frame.grid(row=6, column=0, padx=20, pady=10, sticky="ew")
        self.button_frame.grid_columnconfigure(0, weight=1)
        self.button_frame.grid_columnconfigure(1, weight=1)

        self.btn_skip = ctk.CTkButton(self.button_frame, text="Ignore File", fg_color="#D9534F", hover_color="#C9302C", command=self.handle_skip)
        self.btn_skip.grid(row=0, column=0, padx=(0, 10), sticky="ew")

        self.btn_organize = ctk.CTkButton(self.button_frame, text="Organize File", fg_color="#5CB85C", hover_color="#4CAE4C", command=self.handle_organization)
        self.btn_organize.grid(row=0, column=1, padx=(10, 0), sticky="ew")

    def handle_skip(self):
        print(f"[User Action] Skipped processing for: {self.file_name}")
        self.withdraw()  # Instantly hides the window from the user visually
        self.quit()      # Cleanly stops the internal Tkinter event loop

    def handle_organization(self):
        selected_folderName = self.folder_selector.get()
        target_directory = self.file_path.parent / selected_folderName
        target_directory.mkdir(exist_ok=True) # Creating the folder if it's new happens automatically here!
        
        target_destination = target_directory / self.file_name
        
        try:
            os.rename(self.file_path, target_destination)
            print(f"[Success] Moved {self.file_name} -> {target_directory}")
        except Exception as e:
            print(f"[Error] Failed to move file: {e}")
            
        self.withdraw()  # Instantly hides the window from the user visually
        self.quit()      # Cleanly stops the internal Tkinter event loop

    
        
    def ask_ai_for_routing(self, text_preview: str, existing_folders: list) -> dict:
        """
        Executes a conceptual analysis via Gemini API with built-in 
        retry logic to handle server-side 503 congestion.
        """
        import time
        fallback = {"status": "NONE", "folder": "Unsorted Notes"}
        fallback = {"status": "NONE", "folder": "Unsorted Notes"}
        api_key = os.environ.get("GEMINI_API_KEY")
        
        if not api_key:
            print("[AI Warning] GEMINI_API_KEY environment variable not detected. Reverting to safe layout.")
            return fallback

        prompt = f"""
        You are an intelligent academic file sorting system. Analyze this document excerpt:
        "{text_preview}"
        
        Your job is to cross-reference this excerpt against the folders currently on the user's desktop:
        {existing_folders}
        
        Select the best placement decision following these strict rules:
        1. If the concept strongly maps to an existing folder name, select that folder name.
        2. If it does NOT fit any existing folders but belongs to a clear academic subject area (e.g. Thermodynamics, Organic Chemistry, Plant Pathology), create a brand new 2-3 word capitalized subject title.
        3. If the document preview is generic, unclassifiable, or corrupted text, return NONE.
        
        You MUST respond in this exact structured string format only:
        STATUS: [EXISTING or NEW or NONE]
        FOLDER: [The folder name chosen]
        """

        max_retries = 3
        for attempt in range(max_retries):
            try:
                client = genai.Client(api_key=api_key)
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                
                raw_text = response.text.strip()
                clean_text = raw_text.replace("**", "").replace("`", "")
                lines = clean_text.split("\n")
                
                status = "NONE"
                folder_name = "Unsorted Notes"
                
                for line in lines:
                    if "STATUS:" in line:
                        status = line.split("STATUS:")[1].strip()
                    elif "FOLDER:" in line:
                        folder_name = line.split("FOLDER:")[1].strip()
                        
                return {"status": status, "folder": folder_name}
                
            except Exception as e:
                # If it's a server capacity issue, wait and try again
                if "503" in str(e) and attempt < max_retries - 1:
                    print(f"[AI Server Busy] 503 error on attempt {attempt + 1}. Retrying in 2 seconds...")
                    time.sleep(2)
                else:
                    print(f"[AI Integration Error] Code fallback engaged: {e}")
                    return fallback