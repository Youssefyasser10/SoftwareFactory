import tkinter as tk
from tkinter import ttk

class UniversityManagementApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("إدارة الجامعات والكليات")
        self.root.geometry("1000x700")
        self.setup_ui()

    def setup_ui(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Main Frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=("nsew"))
        
        # Sidebar
        sidebar = ttk.Frame(main_frame, width=200)
        sidebar.grid(row=0, column=0, sticky=("ns"))
        sidebar.pack_propagate(False)
        
        ttk.Label(sidebar, text="القائمة الرئيسية", font=("Arial", 14, "bold")).pack(pady=10)
        
        menu_items = ["الجامعات", "الكليات", "الأقسام", "المقررات", "الطلاب", "الموظفون", "التقارير"]
        for item in menu_items:
            btn = ttk.Button(sidebar, text=item, command=lambda x=item: self.show_page(x))
            btn.pack(fill="x", pady=2)

        # Content Area
        self.content_frame = ttk.Frame(main_frame)
        self.content_frame.grid(row=0, column=1, sticky=("nsew"), padx=10)
        
        self.show_page("الجامعات")

    def show_page(self, page_name):
        for widget in self.content_frame.winfo_children():
            widget.destroy()
            
        ttk.Label(self.content_frame, text=f"صفحة: {page_name}", font=("Arial", 16)).pack(pady=20)
        ttk.Label(self.content_frame, text="هنا ستظهر بيانات " + page_name).pack()

    def run(self):
        self.root.mainloop()