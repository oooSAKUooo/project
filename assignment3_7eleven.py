import time
import threading
import tkinter as tk
from tkinter import messagebox, simpledialog

from NFC_Reader import NFC_Reader
from db_manager import get_card, register_card, topup_card
from ftp_manager import update_local_db_from_central, sync_with_central
from email_manager import generate_otp, send_otp

class SevenElevenApp:
    def __init__(self, root):
        self.root = root
        self.root.title("TollWay Counter Service")
        self.root.geometry("640x560")
        self.root.configure(bg="#F4F6F8")
        self.root.resizable(False, False)

        # Custom Fonts
        self.font_header = ("Helvetica", 20, "bold")
        self.font_title = ("Helvetica", 28, "bold")
        self.font_main = ("Helvetica", 18)
        self.font_sub = ("Helvetica", 16)
        self.font_small = ("Helvetica", 14)

        # Colors - Minimalist Blue Theme
        self.c_bg = "#F0F4F8"
        self.c_panel = "#FFFFFF"
        self.c_text_dark = "#102A43"
        self.c_text_muted = "#627D98"
        self.c_primary = "#1864AB"    # Deep Blue
        self.c_primary_hover = "#1971C2" # Lighter Blue
        self.c_accent = "#339AF0"     # Bright Blue
        self.c_danger = "#E03131"
        self.c_danger_hover = "#C92A2A"
        self.c_input_bg = "#F8F9FA"
        self.c_input_border = "#D9E2EC"

        self.setup_ui()
        
        # State Management
        self.reader = None
        self.is_running = True
        self.current_card = None
        self.current_state = "IDLE"
        self.otp_code = None
        self.email = None
        
        # System Init
        self.init_system()

    def create_rounded_rect(self, canvas, x1, y1, x2, y2, radius=25, **kwargs):
        points = [x1+radius, y1,
                  x1+radius, y1,
                  x2-radius, y1,
                  x2-radius, y1,
                  x2, y1,
                  x2, y1+radius,
                  x2, y1+radius,
                  x2, y2-radius,
                  x2, y2-radius,
                  x2, y2,
                  x2-radius, y2,
                  x2-radius, y2,
                  x1+radius, y2,
                  x1+radius, y2,
                  x1, y2,
                  x1, y2-radius,
                  x1, y2-radius,
                  x1, y1+radius,
                  x1, y1+radius,
                  x1, y1]
        return canvas.create_polygon(points, **kwargs, smooth=True)

    def _on_enter(self, e, widget, color):
        widget['background'] = color

    def _on_leave(self, e, widget, color):
        widget['background'] = color

    def create_custom_button(self, parent, text, bg_color, hover_color, fg_color, command, font=None):
        if font is None:
            font = self.font_main
            
        btn = tk.Button(
            parent,
            text=text,
            font=font,
            bg=bg_color,
            fg=fg_color,
            activebackground=hover_color,
            activeforeground=fg_color,
            bd=0,
            relief="flat",
            cursor="hand2",
            command=command,
            padx=20,
            pady=10
        )
        
        # Add hover effects
        btn.bind("<Enter>", lambda e, b=btn, c=hover_color: self._on_enter(e, b, c))
        btn.bind("<Leave>", lambda e, b=btn, c=bg_color: self._on_leave(e, b, c))
        
        return btn

    def setup_ui(self):
        # 1. Header (Branding)
        self.header_frame = tk.Frame(self.root, bg=self.c_panel, height=70)
        self.header_frame.pack(fill=tk.X)
        self.header_frame.pack_propagate(False)

        # 3-color top bar (Blue shades)
        bar_frame = tk.Frame(self.header_frame, height=8)
        bar_frame.pack(fill=tk.X, side=tk.TOP)
        tk.Frame(bar_frame, bg="#1864AB", height=8).pack(side=tk.LEFT, expand=True, fill=tk.X) # Dark Blue
        tk.Frame(bar_frame, bg="#228BE6", height=8).pack(side=tk.LEFT, expand=True, fill=tk.X) # Mid Blue
        tk.Frame(bar_frame, bg="#4DABF7", height=8).pack(side=tk.LEFT, expand=True, fill=tk.X) # Light Blue

        tk.Label(
            self.header_frame, 
            text="TOLLWAY COUNTER SERVICE", 
            font=self.font_header, 
            bg=self.c_panel, 
            fg=self.c_text_dark
        ).pack(pady=15)

        # 2. Main Content Card
        self.content_frame = tk.Frame(self.root, bg=self.c_bg)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=40, pady=25)

        # Create a clean white card for interactions
        self.card_frame = tk.Frame(
            self.content_frame, 
            bg=self.c_panel, 
            highlightbackground=self.c_input_border, 
            highlightthickness=1
        )
        self.card_frame.pack(fill=tk.BOTH, expand=True)

        # --- Card Contents ---
        
        # Top Spacer
        tk.Frame(self.card_frame, bg=self.c_panel, height=20).pack(fill=tk.X)

        # Status Wrapper to fix height
        self.status_wrapper = tk.Frame(self.card_frame, bg=self.c_panel, height=130)
        self.status_wrapper.pack(fill=tk.X)
        self.status_wrapper.pack_propagate(False)

        # Status Icon/Text
        self.status_label = tk.Label(
            self.status_wrapper, 
            text="กำลังเตรียมระบบ...", 
            font=self.font_title, 
            bg=self.c_panel, 
            fg=self.c_text_dark
        )
        self.status_label.pack(pady=(10, 5))

        # Sub Status (Details)
        self.info_label = tk.Label(
            self.status_wrapper, 
            text="รอรับข้อมูลเริ่มต้น...", 
            font=self.font_sub, 
            bg=self.c_panel, 
            fg=self.c_text_muted,
            justify="center",
            wraplength=450
        )
        self.info_label.pack(pady=(0, 5))

        # Input Area (Hidden by default)
        self.input_frame = tk.Frame(self.card_frame, bg=self.c_panel)
        self.input_var = tk.StringVar()
        
        self.input_entry = tk.Entry(
            self.input_frame,
            textvariable=self.input_var,
            font=("Helvetica", 24),
            justify="center",
            bg=self.c_input_bg,
            fg=self.c_text_dark,
            bd=1,
            relief="solid",
            highlightbackground=self.c_input_border,
            highlightthickness=1,
            highlightcolor=self.c_primary
        )
        
        # Action Buttons Area
        self.action_frame = tk.Frame(self.card_frame, bg=self.c_panel)
        
        # Primary Action Button
        self.action_btn = self.create_custom_button(
            self.action_frame, 
            text="ตกลง", 
            bg_color=self.c_primary, 
            hover_color=self.c_primary_hover, 
            fg_color="white", 
            command=self.handle_action
        )
        
        # Cancel Action Button
        self.cancel_btn = self.create_custom_button(
            self.action_frame, 
            text="ยกเลิก", 
            bg_color="#E2E8F0", 
            hover_color="#CBD5E0", 
            fg_color=self.c_text_dark, 
            command=self.reset_to_idle,
            font=self.font_sub
        )

        # Secondary (Mock) Button Space (Bottom of card)
        self.sim_frame = tk.Frame(self.card_frame, bg=self.c_panel)
        self.sim_btn = self.create_custom_button(
            self.sim_frame, 
            text="จำลองการแตะบัตร (Test Mode)", 
            bg_color="#EDF2F7", 
            hover_color="#E2E8F0", 
            fg_color=self.c_text_muted, 
            command=self.sim_tap,
            font=self.font_small
        )

        # Bind Enter key globally to primary action
        self.root.bind('<Return>', lambda event: self.handle_action_event())

    def handle_action_event(self):
        if self.action_btn.winfo_ismapped() and self.action_btn.cget('state') != 'disabled':
            self.handle_action()

    # --- System Logic ---

    def init_system(self):
        self.set_status("กำลังอัปเดตฐานข้อมูล", "รอรับข้อมูลเริ่มต้นจากส่วนกลาง...")
        threading.Thread(target=self._system_startup_task, daemon=True).start()

    def _system_startup_task(self):
        update_local_db_from_central()
        
        try:
            self.reader = NFC_Reader()
            if not self.reader.is_ready():
                print("ไม่พบเครื่องอ่าน NFC ระบบจะใช้โหมดจำลอง")
                self.reader = None
        except Exception:
            self.reader = None

        threading.Thread(target=self.background_ftp_sync, args=(120,), daemon=True).start()
        threading.Thread(target=self.nfc_polling, daemon=True).start()
        
        self.root.after(0, self.reset_to_idle)
        
    def background_ftp_sync(self, interval):
        while self.is_running:
            time.sleep(interval)
            print("[Background] ซิงค์ข้อมูลข้ามสาขา (FTP)...")
            sync_with_central()

    def nfc_polling(self):
        while self.is_running:
            if self.current_state == "IDLE" and self.reader:
                uid = self.reader.read_uid()
                if uid:
                    self.root.after(0, self.process_card, uid)
                    time.sleep(3)
            time.sleep(0.5)

    def sim_tap(self):
        uid = simpledialog.askstring("Simulate Card", "จำลองการแตะบัตร (Mock)\n\nกรุณากรอก Card ID:", parent=self.root)
        if uid:
            self.process_card(uid)

    def reset_to_idle(self):
        self.current_card = None
        self.current_state = "IDLE"
        self.otp_code = None
        self.email = None
        
        # Hide interactive elements step by step cleanly
        self.input_entry.pack_forget()
        self.input_frame.pack_forget()
        
        self.action_btn.pack_forget()
        self.cancel_btn.pack_forget()
        self.action_frame.pack_forget()
        
        self.sim_btn.pack_forget()
        self.sim_frame.pack_forget()
        
        self.input_var.set("")
        
        if self.reader:
            self.set_status("พร้อมให้บริการ", "กรุณาแตะบัตรที่เครื่องอ่าน NFC")
            self.status_label.config(fg=self.c_primary)
        else:
            self.set_status("ระบบทำงานในหน้าต่างจำลอง", "ไม่มีเครื่องอ่าน NFC เชื่อมต่ออยู่")
            self.status_label.config(fg=self.c_text_dark)
            self.sim_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=20)
            self.sim_btn.pack()

    def set_status(self, main_text, sub_text=""):
        self.status_label.config(text=main_text, fg=self.c_text_dark)
        self.info_label.config(text=sub_text)
        self.root.update_idletasks()

    def show_inputs(self, btn_text):
        self.sim_frame.pack_forget()
        
        # Explicitly hide all elements to reset internal pack order
        self.input_frame.pack_forget()
        self.action_frame.pack_forget()
        
        # 1. Text Input First
        self.input_frame.pack(fill=tk.X, padx=50, pady=(5, 10)) # Tighten padding 
        self.input_entry.pack(fill=tk.X, ipady=8)               # Keep height consistent
        self.input_entry.focus()
        
        # 2. Action Buttons Section (ตกลง -> ยกเลิก)
        self.action_frame.pack(fill=tk.X, pady=(0, 10), padx=40)
        self.action_btn.config(text=btn_text, state="normal")
        self.action_btn.pack(fill=tk.X, pady=(0, 10))
        self.cancel_btn.pack(fill=tk.X)

    def process_card(self, card_id):
        self.current_card = card_id
        card = get_card(card_id)
        
        if not card or not card.get('is_registered'):
            self.current_state = "WAIT_EMAIL"
            self.set_status("ลงทะเบียนบัตรใหม่", "กรุณากรอก Email ของคุณ เพื่อรับรหัสยืนยันตัวตน (OTP)")
            self.input_var.set("")
            self.show_inputs("ส่งรหัส OTP ทางอีเมล")
        else:
            self.show_topup(card)

    def show_topup(self, card):
        self.current_state = "WAIT_TOPUP"
        bal = card['balance']
        email = card['email']
        
        self.set_status(f"ยอดคงเหลือ ฿{bal:.2f}", f"ผู้ถือบัตร: {email}\n\nระบุจำนวนเงินที่ต้องการเติมเข้าบัตร:")
        self.input_var.set("0")
        self.show_inputs("เติมเงิน")
        self.input_entry.selection_range(0, tk.END)

    def handle_action(self):
        if self.current_state == "WAIT_EMAIL":
            email = self.input_var.get().strip()
            if not email or "@" not in email:
                messagebox.showerror("Warning", "กรุณากรอกอีเมลให้ถูกต้อง", parent=self.root)
                return
            
            self.email = email
            self.set_status("กำลังเชื่อมต่ออีเมล...", "โปรดรอสักครู่ ระบบกำลังจัดส่งรหัส...")
            self.action_btn.config(state="disabled")
            
            threading.Thread(target=self._send_otp_task, args=(email,), daemon=True).start()
            
        elif self.current_state == "WAIT_OTP":
            user_opt = self.input_var.get().strip()
            if user_opt == self.otp_code:
                register_card(self.current_card, self.email)
                messagebox.showinfo("Success", "ลงทะเบียนสำเร็จเรียบร้อยแล้ว!", parent=self.root)
                card = get_card(self.current_card)
                self.show_topup(card)
            else:
                messagebox.showerror("Error", "รหัส OTP ไม่ถูกต้อง กรุณาลองใหม่", parent=self.root)
                self.input_var.set("")
                self.input_entry.focus()
                
        elif self.current_state == "WAIT_TOPUP":
            try:
                amt = float(self.input_var.get().strip())
                if amt < 0:
                    raise ValueError
                elif amt == 0:
                    self.reset_to_idle()
                    return
            except ValueError:
                messagebox.showerror("Warning", "กรุณากรอกเป็นตัวเลขที่มากกว่าศูนย์เท่านั้น", parent=self.root)
                return
            
            topup_card(self.current_card, amt)
            card = get_card(self.current_card)
            new_bal = card['balance']
            
            messagebox.showinfo("Top-up Success", f"เติมเงินเข้าบัตร ฿{amt:.2f} สำเร็จ!\n\nยอดเงินคงเหลือปัจจุบัน: ฿{new_bal:.2f}", parent=self.root)
            self.reset_to_idle()

    def _send_otp_task(self, email):
        otp = generate_otp()
        success = send_otp(email, otp)
        self.root.after(0, self._on_otp_sent, success, otp)
        
    def _on_otp_sent(self, success, otp):
        self.action_btn.config(state="normal")
        if success:
            self.otp_code = otp
            self.current_state = "WAIT_OTP"
            self.set_status("รหัสยืนยันถูกส่งแล้ว", f"กรุณากรอก 6 หลักจากอีเมล:\n{self.email}")
            self.input_var.set("")
            self.action_btn.config(text="ยืนยันรหัส OTP")
            self.input_entry.focus()
        else:
            messagebox.showerror("Network Error", "ไม่สามารถส่งอีเมลได้ โปรดตรวจสอบการตั้งค่า SMTP", parent=self.root)
            self.reset_to_idle()

    def on_close(self):
        self.is_running = False
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = SevenElevenApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    
    # Position window in screen center natively
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry('{}x{}+{}+{}'.format(width, height, x, y))
    
    root.mainloop()
