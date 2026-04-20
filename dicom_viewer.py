import tkinter as tk
from tkinter import filedialog, messagebox
import pydicom
import numpy as np
from PIL import Image, ImageTk
import os

class DicomViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("DICOM 医学影像查看器")
        self.root.geometry("1200x800")
        
        self.dicom_data = None
        self.pixel_array = None
        self.original_wl = None
        self.original_ww = None
        self.current_wl = None
        self.current_ww = None
        self.is_adjusting = False
        self.last_mouse_x = 0
        self.last_mouse_y = 0
        self.photo = None
        
        self.setup_ui()
        
    def setup_ui(self):
        main_frame = tk.Frame(self.root, bg="#f0f0f0")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        left_frame = tk.Frame(main_frame, bg="#f0f0f0")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        right_frame = tk.Frame(main_frame, bg="#ffffff", width=250)
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        right_frame.pack_propagate(False)
        
        toolbar = tk.Frame(left_frame, bg="#e0e0e0")
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        self.load_btn = tk.Button(toolbar, text="📂 打开DICOM文件", 
                                   command=self.load_dicom,
                                   font=("Arial", 10, "bold"),
                                   bg="#4a7c59",
                                   fg="white",
                                   relief=tk.RAISED,
                                   padx=15,
                                   pady=5)
        self.load_btn.pack(side=tk.LEFT, padx=5)
        
        self.reset_btn = tk.Button(toolbar, text="🔄 还原初始状态",
                                    command=self.reset_window_level,
                                    font=("Arial", 10, "bold"),
                                    bg="#d9534f",
                                    fg="white",
                                    relief=tk.RAISED,
                                    padx=15,
                                    pady=5,
                                    state=tk.DISABLED)
        self.reset_btn.pack(side=tk.LEFT, padx=5)
        
        instruction_label = tk.Label(toolbar, 
                                     text="提示: 鼠标左键拖动 → 左右调节窗宽，上下调节窗位",
                                     font=("Arial", 9),
                                     bg="#e0e0e0",
                                     fg="#666666")
        instruction_label.pack(side=tk.LEFT, padx=20)
        
        self.image_frame = tk.Frame(left_frame, bg="#2b2b2b", relief=tk.SUNKEN, bd=2)
        self.image_frame.pack(fill=tk.BOTH, expand=True)
        
        self.image_canvas = tk.Canvas(self.image_frame, bg="#2b2b2b", 
                                       highlightthickness=0)
        self.image_canvas.pack(fill=tk.BOTH, expand=True)
        
        self.image_canvas.bind("<Button-1>", self.on_mouse_down)
        self.image_canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.image_canvas.bind("<Motion>", self.on_mouse_move)
        self.image_canvas.bind("<Leave>", self.on_mouse_leave)
        
        info_title = tk.Label(right_frame, text="影像信息", 
                               font=("Arial", 12, "bold"),
                               bg="#ffffff")
        info_title.pack(pady=(10, 15))
        
        self.info_frame = tk.Frame(right_frame, bg="#ffffff")
        self.info_frame.pack(fill=tk.X, padx=10)
        
        self.file_info = {
            "文件名": tk.StringVar(value="未加载"),
            "图像尺寸": tk.StringVar(value="-- x --"),
            "像素深度": tk.StringVar(value="-- 位"),
            "初始窗宽": tk.StringVar(value="--"),
            "初始窗位": tk.StringVar(value="--"),
        }
        
        labels = ["文件名", "图像尺寸", "像素深度", "初始窗宽", "初始窗位"]
        for i, label_text in enumerate(labels):
            frame = tk.Frame(self.info_frame, bg="#ffffff")
            frame.pack(fill=tk.X, pady=3)
            
            lbl = tk.Label(frame, text=f"{label_text}:", 
                            font=("Arial", 9, "bold"),
                            bg="#ffffff", anchor="w", width=10)
            lbl.pack(side=tk.LEFT)
            
            val_lbl = tk.Label(frame, textvariable=self.file_info[label_text],
                                font=("Arial", 9),
                                bg="#ffffff", fg="#333333", anchor="w")
            val_lbl.pack(side=tk.LEFT)
        
        separator = tk.Frame(right_frame, height=2, bg="#cccccc")
        separator.pack(fill=tk.X, pady=20)
        
        adjust_title = tk.Label(right_frame, text="当前调节值", 
                               font=("Arial", 12, "bold"),
                               bg="#ffffff")
        adjust_title.pack(pady=(0, 15))
        
        self.adjust_frame = tk.Frame(right_frame, bg="#ffffff")
        self.adjust_frame.pack(fill=tk.X, padx=10)
        
        self.adjust_info = {
            "当前窗宽": tk.StringVar(value="--"),
            "当前窗位": tk.StringVar(value="--"),
        }
        
        for label_text in ["当前窗宽", "当前窗位"]:
            frame = tk.Frame(self.adjust_frame, bg="#f8f8f8", relief=tk.RAISED, bd=1)
            frame.pack(fill=tk.X, pady=5, padx=5)
            
            lbl = tk.Label(frame, text=f"{label_text}:", 
                            font=("Arial", 10, "bold"),
                            bg="#f8f8f8", anchor="w")
            lbl.pack(side=tk.LEFT, padx=5)
            
            val_lbl = tk.Label(frame, textvariable=self.adjust_info[label_text],
                                font=("Arial", 12, "bold"),
                                bg="#f8f8f8", fg="#4a7c59", anchor="e")
            val_lbl.pack(side=tk.RIGHT, padx=5)
        
        separator2 = tk.Frame(right_frame, height=2, bg="#cccccc")
        separator2.pack(fill=tk.X, pady=20)
        
        pixel_title = tk.Label(right_frame, text="鼠标位置像素值", 
                             font=("Arial", 12, "bold"),
                             bg="#ffffff")
        pixel_title.pack(pady=(0, 15))
        
        self.pixel_frame = tk.Frame(right_frame, bg="#ffffff")
        self.pixel_frame.pack(fill=tk.X, padx=10)
        
        self.pixel_info = {
            "坐标": tk.StringVar(value="--, --"),
            "像素值": tk.StringVar(value="--"),
        }
        
        for label_text in ["坐标", "像素值"]:
            frame = tk.Frame(self.pixel_frame, bg="#fff3cd", relief=tk.RAISED, bd=1)
            frame.pack(fill=tk.X, pady=5, padx=5)
            
            lbl = tk.Label(frame, text=f"{label_text}:", 
                            font=("Arial", 10, "bold"),
                            bg="#fff3cd", anchor="w")
            lbl.pack(side=tk.LEFT, padx=5)
            
            val_lbl = tk.Label(frame, textvariable=self.pixel_info[label_text],
                                font=("Arial", 12, "bold"),
                                bg="#fff3cd", fg="#856404", anchor="e")
            val_lbl.pack(side=tk.RIGHT, padx=5)
        
        status_frame = tk.Frame(right_frame, bg="#ffffff")
        status_frame.pack(fill=tk.X, pady=10, padx=10)
        
        self.status_label = tk.Label(status_frame, text="请打开DICOM文件开始查看",
                                    font=("Arial", 9),
                                    bg="#ffffff", fg="#666666")
        self.status_label.pack()
    
    def load_dicom(self):
        file_path = filedialog.askopenfilename(
            title="选择DICOM文件",
            filetypes=[("DICOM文件", "*.dcm"), ("所有文件", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            self.dicom_data = pydicom.dcmread(file_path)
            self.pixel_array = self.dicom_data.pixel_array.astype(np.float64)
            
            if hasattr(self.dicom_data, 'RescaleSlope') and hasattr(self.dicom_data, 'RescaleIntercept'):
                self.pixel_array = (self.pixel_array * self.dicom_data.RescaleSlope) + self.dicom_data.RescaleIntercept
            
            self.get_default_window()
            
            self.file_info["文件名"].set(os.path.basename(file_path))
            self.file_info["图像尺寸"].set(f"{self.pixel_array.shape[1]} x {self.pixel_array.shape[0]}")
            self.file_info["像素深度"].set(f"{self.dicom_data.BitsStored} 位")
            self.file_info["初始窗宽"].set(f"{int(self.original_ww)}")
            self.file_info["初始窗位"].set(f"{int(self.original_wl)}")
            
            self.update_display()
            
            self.reset_btn.config(state=tk.NORMAL)
            self.status_label.config(text="文件加载成功！鼠标拖动调节窗宽窗位")
            
        except Exception as e:
            messagebox.showerror("错误", f"无法加载DICOM文件:\n{str(e)}")
            return
    
    def get_default_window(self):
        if hasattr(self.dicom_data, 'WindowWidth') and hasattr(self.dicom_data, 'WindowCenter'):
            ww = self.dicom_data.WindowWidth
            wl = self.dicom_data.WindowCenter
            
            if isinstance(ww, pydicom.multival.MultiValue) or isinstance(ww, list):
                ww = ww[0]
            if isinstance(wl, pydicom.multival.MultiValue) or isinstance(wl, list):
                wl = wl[0]
            
            self.original_ww = float(ww)
            self.original_wl = float(wl)
        else:
            min_val = np.min(self.pixel_array)
            max_val = np.max(self.pixel_array)
            self.original_ww = max_val - min_val
            self.original_wl = (max_val + min_val) / 2
        
        self.current_ww = self.original_ww
        self.current_wl = self.original_wl
        
        self.adjust_info["当前窗宽"].set(f"{int(self.current_ww)}")
        self.adjust_info["当前窗位"].set(f"{int(self.current_wl)}")
    
    def apply_window_level(self):
        if self.pixel_array is None:
            return None
        
        min_val = self.current_wl - self.current_ww / 2
        max_val = self.current_wl + self.current_ww / 2
        
        windowed = np.clip(self.pixel_array, min_val, max_val)
        
        windowed = ((windowed - min_val) / (max_val - min_val) * 255.0)
        windowed = windowed.astype(np.uint8)
        
        return windowed
    
    def update_display(self):
        if self.pixel_array is None:
            return
        
        windowed_image = self.apply_window_level()
        
        height, width = windowed_image.shape
        
        img = Image.fromarray(windowed_image)
        
        canvas_width = self.image_canvas.winfo_width()
        canvas_height = self.image_canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width = 800
            canvas_height = 600
        
        scale_x = canvas_width / width
        scale_y = canvas_height / height
        scale = min(scale_x, scale_y)
        
        new_width = int(width * scale)
        new_height = int(height * scale)
        
        if new_width > 0 and new_height > 0:
            img = img.resize((new_width, new_height), Image.LANCZOS)
        else:
            img = img.resize((width, height), Image.LANCZOS)
        
        self.photo = ImageTk.PhotoImage(img)
        
        self.image_canvas.delete("all")
        
        x_offset = (canvas_width - img.width) // 2
        y_offset = (canvas_height - img.height) // 2
        
        self.image_canvas.create_image(x_offset, y_offset, anchor=tk.NW, image=self.photo)
        
        self.image_canvas.image_width = img.width
        self.image_canvas.image_height = img.height
        self.image_canvas.x_offset = x_offset
        self.image_canvas.y_offset = y_offset
        self.image_canvas.original_width = width
        self.image_canvas.original_height = height
    
    def on_mouse_down(self, event):
        if self.pixel_array is None:
            return
        
        self.is_adjusting = True
        self.last_mouse_x = event.x
        self.last_mouse_y = event.y
        
        self.status_label.config(text="正在调节窗宽窗位...")
    
    def on_mouse_up(self, event):
        self.is_adjusting = False
        self.status_label.config(text="调节完成")
    
    def on_mouse_move(self, event):
        if self.pixel_array is None:
            return
        
        if self.is_adjusting:
            delta_x = event.x - self.last_mouse_x
            delta_y = event.y - self.last_mouse_y
            
            ww_factor = 2.0
            wl_factor = 2.0
            
            self.current_ww += delta_x * ww_factor
            self.current_wl -= delta_y * wl_factor
            
            self.current_ww = max(1, self.current_ww)
            
            self.adjust_info["当前窗宽"].set(f"{int(self.current_ww)}")
            self.adjust_info["当前窗位"].set(f"{int(self.current_wl)}")
            
            self.update_display()
            
            self.last_mouse_x = event.x
            self.last_mouse_y = event.y
        
        self.update_pixel_value(event)
    
    def update_pixel_value(self, event):
        if self.pixel_array is None:
            return
        
        if not hasattr(self.image_canvas, 'x_offset'):
            return
        
        x = event.x - self.image_canvas.x_offset
        y = event.y - self.image_canvas.y_offset
        
        if x < 0 or y < 0 or x >= self.image_canvas.image_width or y >= self.image_canvas.image_height:
            self.pixel_info["坐标"].set("--, --")
            self.pixel_info["像素值"].set("--")
            return
        
        original_x = int(x * self.image_canvas.original_width / self.image_canvas.image_width)
        original_y = int(y * self.image_canvas.original_height / self.image_canvas.image_height)
        
        original_x = min(original_x, self.image_canvas.original_width - 1)
        original_y = min(original_y, self.image_canvas.original_height - 1)
        
        pixel_value = self.pixel_array[original_y, original_x]
        
        self.pixel_info["坐标"].set(f"{original_x}, {original_y}")
        self.pixel_info["像素值"].set(f"{int(pixel_value)}")
    
    def on_mouse_leave(self, event):
        self.pixel_info["坐标"].set("--, --")
        self.pixel_info["像素值"].set("--")
    
    def reset_window_level(self):
        if self.original_wl is None or self.original_ww is None:
            return
        
        self.current_wl = self.original_wl
        self.current_ww = self.original_ww
        
        self.adjust_info["当前窗宽"].set(f"{int(self.current_ww)}")
        self.adjust_info["当前窗位"].set(f"{int(self.current_wl)}")
        
        self.update_display()
        
        self.status_label.config(text="已还原至初始状态")

def main():
    root = tk.Tk()
    app = DicomViewer(root)
    root.mainloop()

if __name__ == "__main__":
    main()
