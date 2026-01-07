import tkinter as tk
from tkinter import filedialog, ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import pandas as pd
import os
from datetime import datetime


colors = plt.rcParams['axes.prop_cycle'].by_key()['color']
"""
TODO 
- Fit File View
- Parent issue with checkboxes
"""
class File():
    def __init__(self, filepath, index, cb_parent): 
        self.index = index #the index of the File object in Moxy App files dict 
        self.cb_parent = cb_parent
        self.filepath = filepath 
        self.name = self.extract_name()
        self.color = colors[self.index % len(colors)]

        self.thb_visible = tk.IntVar()
        self.spo2_visible = tk.IntVar(value=1)


        self.checkbutton = self.create_file_cb()
        self.df = self.read_file()
        self.cb_parent = cb_parent
        self.filtered_df = None
        
    
    def extract_name(self): 
        """Extract the filename (without extension) from the full path."""
        return os.path.splitext(os.path.basename(self.filepath))[0]
    
    def create_file_cb (self):
            tk.Label(self.cb_parent, text=self.name, fg = self.color).grid(row=self.index, column=0, sticky="w")
            tk.Checkbutton(self.cb_parent, variable=self.spo2_visible).grid(row=self.index, column=4)
            tk.Checkbutton(self.cb_parent, variable=self.thb_visible).grid(row=self.index, column=5)
        
    def read_file(self):

        
        columns = [ 'mm-dd', 'hh:mm:ss', 'SmO2 Live', 'SmO2 Averaged', 'THb', 'Lap', 'Session Ct', ' Unnamed: 7']

        df = pd.read_csv(self.filepath, skiprows = 4, names = columns)

        df['time'] = pd.to_datetime(df['hh:mm:ss'], format='%H:%M:%S', errors='coerce')

        return df
    
    
class MoxyApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Moxy Viewer")
        self.state("zoomed")  # Fullscreen on Windows
        self.files = {}
        self.canvas = None
        self.toolbar = None

        
        self.file_frame = None 
        self.top_frame = None

        self._build_frames()
        self._build_widgets()
    
    def printMemo(self, memo): 
        print(memo)

    def showState(self, text, var): 
        print (f"{text} is {'checked' if var.get() else 'unchecked'}")
   
    def load_files(self): 

        new_files = filedialog.askopenfilenames(filetypes=[("CSV files", "*.csv")])
        
        new_files_dict = {}

        for index, file in enumerate(new_files): 
            if file not in self.files: 
                new_files_dict[file] = File(file, index, self.file_frame)

        self.files = self.files | new_files_dict 
    

    def create_graph(self):
        
        self.filter_dfs()
        '''start debuging colors here!!!'''
        fig, axs = plt.subplots(figsize = (12,4))

        for filepath, file in self.files.items():

            df = file.filtered_df

            if file.spo2_visible.get(): 
                ################  SmO2 ##############
                axs.plot(df['time'], df['SmO2 Live'], label=file.name, color = file.color)

                axs.set_xlabel("Duration (minutes)")
                axs.set_ylabel("SmO₂ Live (%)")
                axs.set_ylim(0, 100)
                axs.grid(True)
                axs.legend()
                

            if file.thb_visible.get():
                ############### THb ##############
                ax2 = axs.twinx()
                
                ax2.plot(df['time'], df['THb'], color= "red")

                ax2.set_xlabel("Duration (minutes)")
                ax2.set_ylabel("tHb")
                
            
            #############
            self.title("Moxy Plot") 
            plt.tight_layout()
            self.embed_figure(fig)
    
    def embed_figure(self,fig):

        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()

        if self.toolbar is not None:
            self.toolbar.destroy()
            self.toolbar = None
        
        self.canvas = FigureCanvasTkAgg(fig, master=self.plot_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.toolbar = NavigationToolbar2Tk(self.canvas, self.plot_frame)
        self.toolbar.update()
        self.toolbar.pack()

    def filter_dfs(self): 
        
        for filepath, file in self.files.items(): ##Iterate keys here 
            
            #####ANY CB DATAfiltering here ##########
            filtered = file.df 
            

            # Read filter values from widgets
            try:
                min_smo2 = float(self.min_smo2_var.get())
                max_smo2 = float(self.max_smo2_var.get())
            except ValueError:
                print("Invalid SmO₂ bounds")
                return

            #filter most common date. 
            date = (filtered['mm-dd'].mode().iloc[0])
            filtered = filtered[filtered['mm-dd'] == date]
            filtered = filtered[(filtered['SmO2 Live'] >= min_smo2) & (filtered['SmO2 Live']<= max_smo2)]

            if self.graph_as_duration.get(): 
                filtered['Seconds'] = (filtered['time'] - filtered['time'].iloc[0]).dt.total_seconds()
                filtered['time'] = filtered['Seconds'] / 60

            
            file.filtered_df = filtered


    def _build_widgets(self):


        #----------SmO2 filltering ------------#
        self.max_smo2_var = tk.StringVar(value="100")
        max_smo2_label = tk.Label(self.filter_frame2, text="Max SmO2:")
        max_smo2_label.pack()
        max_smo2_entry = tk.Entry(self.filter_frame2, textvariable= self.max_smo2_var)
        max_smo2_entry.pack()

        self.min_smo2_var = tk.StringVar(value="0")
        min_smo2_label = tk.Label(self.filter_frame2, text="Min SmO2:")
        min_smo2_label.pack()
        min_smo2_entry = tk.Entry(self.filter_frame2, textvariable= self.min_smo2_var)
        min_smo2_entry.pack()
        
        self.graph_as_duration = tk.IntVar()
        graph_as_duration_cb = tk.Checkbutton(self.filter_frame2, text = "Graph As Duration", variable = self.graph_as_duration, command = lambda: self.showState("graph_as_duration_cb", self.graph_as_duration))
        graph_as_duration_cb.pack()
        #----------Load CSV ------------#

        """TODO implement new file and filter  here """
        tk.Label(self.header, text='File', font=("Arial", 10, "bold")).grid(row=0, column=1, padx=5, pady=5)
        tk.Label(self.header, text='Spo2', font=("Arial", 10, "bold")).grid(row=0, column=4, padx=5, pady=5)
        tk.Label(self.header, text='TBH', font=("Arial", 10, "bold")).grid(row=0, column=5, padx=5, pady=5)
        
        
        load_btn = tk.Button(self.file_select_frame, text="Load CSV", command= self.load_files)
        load_btn.grid(row = len(self.files)+5, column = 1)

        #----------Show Graph  ------------#
        show_graph_btn = tk.Button(self.show_btn_frame, text  = "Show Graph", command= self.create_graph )
        show_graph_btn.pack()


    def _build_frames (self): 

        '''
        _________________________________
        | Load CSV   |  x show live SmO2 |
        | x CSV1     |  x Smo2 average   |
        | x CSV2     |  X THb            | 
        |            |  x 10 sec res     |
        |____________|___________________| 
        |                                |
        |                                |
        |     DISPLAY GRAPH HERE!!       |
        |                                |
        |________________________________|
        |   zoom slider here             |
        |________________________________|

         ____________________________
        |File    |   SPO2 Cb | Tbh Cb |
        |File 1  |  Cb       | cb     |
        |File 2  |  Cb       | cb     |                  
        |_____________________________|
        '''

        self.root = tk.Frame()
        self.root.pack()
        
        self.top_frame = tk.Frame(self.root) #parent frame of file and filter frames
        self.top_frame.pack(side="top", fill="x", padx=5, pady=5)
        
        ##############################

        self.selection_frame = tk.Frame(self.top_frame, bd=2,  relief="sunken", width = 200)
        self.selection_frame.pack(side="left", fill="both", padx=5)
        
        self.header = tk.Frame(self.selection_frame, bd=2,  relief="sunken", width = 200)
        self.header.pack()
        
        self.file_frame = tk.Frame(self.selection_frame, bd=2,  relief="sunken", width = 200)
        self.file_frame.pack()

        self.file_select_frame = tk.Frame(self.selection_frame, bd=2,  relief="sunken", width = 200)
        self.file_select_frame.pack()
        
        ###################
        self.filter_frame = tk.Frame(self.top_frame, bd=2, relief="sunken",)
        self.filter_frame.pack(side="left", fill="both", padx=5)

        self.filter_frame2 = tk.Frame(self.top_frame, bd=2, relief="sunken",)
        self.filter_frame2.pack(side="left", fill="both", padx=5)

        self.show_btn_frame = tk.Frame(self.root)
        self.show_btn_frame.pack()

        self.plot_frame = tk.Frame(self.root, bd=2, relief="sunken", height=300)
        self.plot_frame.pack(side="top", fill="both", expand=True, padx=5, pady=5)

if __name__ == "__main__":
    app = MoxyApp()
    app.mainloop()
