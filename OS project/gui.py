import tkinter as tk
import os
import sys
import re
from commands import execute_command, COMMAND_LIST
from history import add_history, history_list

class RedirectText(object):
    def __init__(self, text_widget, tag="output"):
        self.text_widget = text_widget
        self.tag = tag

    def write(self, string):
        self.text_widget.write_output(string, self.tag)

    def flush(self):
        pass

class MiniCLITerminal:
    def __init__(self, root):
        self.root = root
        self.root.title("MiniCLI Terminal")
        
        # Fixed size
        self.root.geometry("800x600")
        self.root.resizable(False, False)
        
        # Dark theme background
        self.root.configure(bg="#121212")

        self.history_index = 0

        self.create_output_area()
        self.create_input_area()
        self.create_autocomplete_box()
        
        # Redirect standard output to our custom object
        sys.stdout = RedirectText(self, "output")
        # Ensure errors are directed appropriately 
        sys.stderr = RedirectText(self, "error")

        self.write_output("\033[92mMiniCLI GUI Started\033[0m\n", "output")
        self.write_output("Type 'help' to see commands\n", "output")

    def create_output_area(self):
        # Frame to hold the Text widget and Scrollbar
        self.output_frame = tk.Frame(self.root, bg="#121212")
        self.output_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 0))

        # Scrollbar
        self.scrollbar = tk.Scrollbar(self.output_frame)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Read-only Text widget for terminal output
        self.output_area = tk.Text(
            self.output_frame,
            wrap=tk.WORD,
            bg="#1e1e1e",           
            fg="#00ff00",           
            font=("Courier New", 12),
            yscrollcommand=self.scrollbar.set,
            state=tk.DISABLED       
        )
        self.output_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.config(command=self.output_area.yview)

        # Configure Text Tags for colors
        self.output_area.tag_config("command", foreground="#00ffff")  # Cyan for commands
        self.output_area.tag_config("output", foreground="#00ff00")   # Green for standard output
        self.output_area.tag_config("error", foreground="#ff0000")    # Red for errors
        
        # Style for clickable file paths
        self.output_area.tag_config("link", foreground="#1e90ff", underline=True)
        self.output_area.tag_bind("link", "<Enter>", lambda e: self.output_area.config(cursor="hand2"))
        self.output_area.tag_bind("link", "<Leave>", lambda e: self.output_area.config(cursor=""))
        self.output_area.tag_bind("link", "<Button-1>", self.open_link)

    def open_link(self, event):
        """Handle clicks on file paths to open them"""
        index = self.output_area.index(f"@{event.x},{event.y}")
        # Find the tag boundaries for the clicked item
        ranges = self.output_area.tag_ranges("link")
        
        for i in range(0, len(ranges), 2):
            if self.output_area.compare(ranges[i], "<=", index) and self.output_area.compare(index, "<=", ranges[i+1]):
                path = self.output_area.get(ranges[i], ranges[i+1])
                # Execute the system default file open command
                if os.name == 'nt':
                    os.startfile(path)
                elif sys.platform == 'darwin':
                    os.system(f'open "{path}"')
                else:
                    os.system(f'xdg-open "{path}"')
                break

    def highlight_links(self, start_index, end_index):
        """Scans for file/directory paths and highlights them"""
        text = self.output_area.get(start_index, end_index)
        
        # Regex to match paths (looks for C:\... or similar patterns and basic file endings)
        # It's a simplified regex prioritizing common folder logic and file extensions over exact URL correctness
        # Handles paths with / or \ 
        path_pattern = re.compile(r'([a-zA-Z]:\\[^\s]+|/[^\s]+\.[a-zA-Z0-9]+|[^\s]+\.(txt|py|md|csv|json))')
        
        for match in path_pattern.finditer(text):
            span = match.span()
            # Calculate the exact Tkinter indices
            start = f"{start_index}+{span[0]}c"
            end = f"{start_index}+{span[1]}c"
            
            # Verify if it actually points to an existing file/directory on the system to avoid false highlights
            path = match.group()
            if os.path.exists(path):
                self.output_area.tag_add("link", start, end)

    def write_output(self, text, tag="output"):
        """Helper method to display outputs with color tags, links, and auto-scroll"""
        if text != "\n" and text != "":
            self.output_area.config(state=tk.NORMAL)
            
            clean_text = text.replace("\033[92m", "").replace("\033[0m", "")
            
            if not clean_text.endswith('\n'):
                clean_text += '\n'
            if clean_text.endswith('\n\n'):
                 clean_text = clean_text[:-1]

            # Track end before insertion to know where new text starts
            start_index = self.output_area.index(tk.END + "-1c")
            
            # Insert text with the specific tag
            self.output_area.insert(tk.END, clean_text, tag)
            
            # Check for file links and tag them
            end_index = self.output_area.index(tk.END + "-1c")
            self.highlight_links(start_index, end_index)

            self.output_area.config(state=tk.DISABLED)
            
            # Ensure automatic scroll to bottom
            self.output_area.see(tk.END)

    def create_input_area(self):
        # Frame to hold the Input entry and prompt label
        self.input_frame = tk.Frame(self.root, bg="#121212")
        self.input_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        # Prompt Label
        self.prompt_label = tk.Label(
            self.input_frame, 
            text="[MiniCLI] > ", 
            fg="#00ff00", 
            bg="#121212",
            font=("Courier New", 12, "bold")
        )
        self.prompt_label.pack(side=tk.LEFT)

        # Entry Widget for user input
        self.input_entry = tk.Entry(
            self.input_frame,
            bg="#1e1e1e",
            fg="#ffffff",
            font=("Courier New", 12),
            insertbackground="#ffffff",  
            relief=tk.FLAT
        )
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        
        # Clear Button
        self.clear_btn = tk.Button(
            self.input_frame, 
            text="Clear", 
            bg="#333333", 
            fg="#ffffff", 
            relief=tk.FLAT,
            command=self.clear_screen
        )
        self.clear_btn.pack(side=tk.RIGHT)

        # Bind keys
        self.input_entry.bind("<Return>", self.process_command)
        self.input_entry.bind("<Up>", self.history_up)
        self.input_entry.bind("<Down>", self.history_down)
        self.input_entry.bind("<KeyRelease>", self.update_autocomplete)
        self.input_entry.bind("<Tab>", self.apply_autocomplete)
        self.input_entry.bind("<FocusOut>", lambda e: self.hide_autocomplete())
        
        # Give focus to the entry box immediately
        self.input_entry.focus()
        
    def create_autocomplete_box(self):
        self.autocomplete_listbox = tk.Listbox(
            self.root, 
            bg="#2e2e2e", 
            fg="#00ff00", 
            font=("Courier New", 12), 
            selectbackground="#444444",
            relief=tk.FLAT,
            height=5
        )
        # Keep it hidden initially
        self.autocomplete_listbox.place_forget()
        self.autocomplete_listbox.bind("<Double-Button-1>", self.apply_autocomplete)

    def update_autocomplete(self, event):
        # Don't trigger on Returns, Arrows, Tabs, or other non-letter keys
        if event.keysym in ("Return", "Up", "Down", "Tab", "Left", "Right"):
            return
            
        current_text = self.input_entry.get().strip()
        
        # Only suggest on the first word (command)
        if not current_text or " " in current_text:
            self.hide_autocomplete()
            return
            
        suggestions = [cmd for cmd in COMMAND_LIST if cmd.startswith(current_text.lower())]
        
        if suggestions:
            self.autocomplete_listbox.delete(0, tk.END)
            for suggestion in suggestions:
                self.autocomplete_listbox.insert(tk.END, suggestion)
                
            # Render listbox visually above the entry box
            x = self.input_entry.winfo_rootx() - self.root.winfo_rootx()
            y = self.input_entry.winfo_rooty() - self.root.winfo_rooty() - 100 # Approx height of listbox
            
            # Make sure y isn't negative
            if y < 0: y = 50 
            
            self.autocomplete_listbox.place(x=x, y=y, width=200)
            self.autocomplete_listbox.selection_set(0) # Select first item
        else:
            self.hide_autocomplete()
            
    def hide_autocomplete(self):
        self.autocomplete_listbox.place_forget()
        
    def apply_autocomplete(self, event=None):
        if self.autocomplete_listbox.winfo_ismapped() and self.autocomplete_listbox.size() > 0:
            selection = self.autocomplete_listbox.curselection()
            if selection:
                selected_cmd = self.autocomplete_listbox.get(selection[0])
                self.input_entry.delete(0, tk.END)
                self.input_entry.insert(0, selected_cmd + " ") # Add space ready for args
                self.hide_autocomplete()
                return "break" # Prevent default Tab behavior

    def clear_screen(self):
        """Action for the Clear button"""
        self.output_area.config(state=tk.NORMAL)
        self.output_area.delete(1.0, tk.END)
        self.output_area.config(state=tk.DISABLED)

    def update_prompt(self):
        """Update prompt to show current working directory"""
        cwd = os.getcwd()
        self.prompt_label.config(text=f"[MiniCLI {cwd}] > ")

    def history_up(self, event):
        """Navigate backward in command history"""
        self.hide_autocomplete()
        if history_list and self.history_index > 0:
            self.history_index -= 1
            self.input_entry.delete(0, tk.END)
            self.input_entry.insert(0, history_list[self.history_index])

    def history_down(self, event):
        """Navigate forward in command history"""
        self.hide_autocomplete()
        if history_list and self.history_index < len(history_list) - 1:
            self.history_index += 1
            self.input_entry.delete(0, tk.END)
            self.input_entry.insert(0, history_list[self.history_index])
        elif self.history_index == len(history_list) - 1:
            self.history_index += 1
            self.input_entry.delete(0, tk.END)

    def process_command(self, event):
        self.hide_autocomplete()
        user_input = self.input_entry.get().strip()
        
        if not user_input:
            return
            
        self.write_output(f"\n{self.prompt_label.cget('text')} {user_input}", "command")
        self.input_entry.delete(0, tk.END)

        add_history(user_input)
        self.history_index = len(history_list) 

        parts = user_input.split()
        command = parts[0].lower()
        args = parts[1:]

        if command == "exit":
            self.write_output("Exiting MiniCLI GUI...", "output")
            self.root.after(1000, self.root.destroy)
            return

        # Execute the command 
        try:
            execute_command(command, args)
        except Exception as e:
            self.write_output(f"Error executing command: {e}", "error")
            
        self.update_prompt()

if __name__ == "__main__":
    root = tk.Tk()
    app = MiniCLITerminal(root)
    app.update_prompt()
    
    # GUI Remains responsive inherently through the mainloop!
    root.mainloop()
