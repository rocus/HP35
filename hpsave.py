                                                                                                                                                              
"""                                                                                                                                                           
HP-35 style RPN calculator with a Qt (PySide) graphical interface.                                                                                            
                                                                                                                                                              
Features                                                                                                                                                      
--------                                                                                                                                                      
- Classic 4-level RPN stack (X, Y, Z, T)                                                                                                                      
- Authentic HP-35 key layout                                                                                                                                  
- Digits 0-9 and decimal point                                                                                                                                
- Arithmetic operators: +, -, ×, ÷                                                                                                                            
- ENTER, CHS, CLx, CLR, backspace                                                                                                                             
- Unary: √x, 1/x, log, ln, e^x, sin, cos, tan (arc mode: arcsin/arccos/arctan)                                                                                
- Binary: x^y                                                                                                                                                 
- Stack: x<>y (swap), R↓ (roll down)                                                                                                                          
- Memory: STO, RCL                                                                                                                                            
- EEX (enter exponent)                                                                                                                                        
- π constant                                                                                                                                                  
- Keyboard support                                                                                                                                            
                                                                                                                                                              
Requires PySide6 (falls back to PySide2 if PySide6 is not installed).                                                                                         
"""                                                                                                                                                           
                                                                                                                                                              
import sys                                                                                                                                                    
import math                                                                                                                                                   
                                                                                                                                                              
try:                                                                                                                                                          
    from PySide6.QtWidgets import (                                                                                                                           
        QApplication, QWidget, QVBoxLayout, QGridLayout,                                                                                                      
        QPushButton, QLabel, QSizePolicy,                                                                                                                     
    )                                                                                                                                                         
    from PySide6.QtCore import Qt                                                                                                                             
    from PySide6.QtGui import QFont                                                                                                                           
    _PYSIDE6 = True                                                                                                                                           
except ImportError:                                                                                                                                           
    from PySide2.QtWidgets import (                                                                                                                           
        QApplication, QWidget, QVBoxLayout, QGridLayout,                                                                                                      
        QPushButton, QLabel, QSizePolicy,                                                                                                                     
    )                                                                                                                                                         
    from PySide2.QtCore import Qt                                                                                                                             
    from PySide2.QtGui import QFont                                                                                                                           
    _PYSIDE6 = False                                                                                                                                          
                                                                                                                                                              
                                                                                                                                                              
class RPNCalculator(QWidget):                                                                                                                                 
    """A simple HP-35 style RPN calculator."""                                                                                                                
                                                                                                                                                              
    def __init__(self):                                                                                                                                       
        super().__init__()                                                                                                                                    
        self.stack = [0.0, 0.0, 0.0, 0.0]                                                                                                                     
        self.entry = ""                                                                                                                                       
        self.entering = False                                                                                                                                 
        self.lift_on_next_entry = False                                                                                                                       
        self.arc_mode = False                                                                                                                                 
        self.memory = 0.0                                                                                                                                     
                                                                                                                                                              
        self.setWindowTitle("HP-35 RPN Calculator")                                                                                                           
        self.setMinimumSize(420, 640)                                                                                                                         
        self.setFocusPolicy(Qt.StrongFocus)                                                                                                                   
        self._build_ui()                                                                                                                                      
        self._update_display()                                                                                                                                
                                                                                                                                                              
    # ------------------------------------------------------------------ UI                                                                                   
    def _build_ui(self):                                                                                                                                      
        main_layout = QVBoxLayout(self)                                                                                                                       
        main_layout.setContentsMargins(12, 12, 12, 12)                                                                                                        
        main_layout.setSpacing(8)                                                                                                                             
                                                                                                                                                              
        title = QLabel("HP-35")                                                                                                                               
        title.setAlignment(Qt.AlignCenter)                                                                                                                    
        title.setFont(QFont("Sans", 14, QFont.Bold))                                                                                                          
        title.setStyleSheet("color: #ffb000;")                                                                                                                
        main_layout.addWidget(title)                                                                                                                          
                                                                                                                                                              
        self.stack_label = QLabel("")                                                                                                                         
        self.stack_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)                                                                                        
        self.stack_label.setFont(QFont("Monospace", 10))                                                                                                      
        self.stack_label.setStyleSheet(                                                                                                                       
            "color: #9a9a9a; background: #1a1a1a; padding: 4px; border-radius: 4px;"                                                                          
        )                                                                                                                                                     
        main_layout.addWidget(self.stack_label)                                                                                                               
                                                                                                                                                              
        self.display = QLabel("0")                                                                                                                            
        self.display.setAlignment(Qt.AlignRight | Qt.AlignVCenter)                                                                                            
        self.display.setFont(QFont("Monospace", 24, QFont.Bold))                                                                                              
        self.display.setStyleSheet(                                                                                                                           
            "color: #ffb000; background: #1a1a1a; padding: 8px; border-radius: 4px;"                                                                          
        )                                                                                                                                                     
        self.display.setMinimumHeight(64)                                                                                                                     
        main_layout.addWidget(self.display)                                                                                                                   
                                                                                                                                                              
        grid = QGridLayout()                                                                                                                                  
        grid.setSpacing(6)                                                                                                                                    
        main_layout.addLayout(grid)                                                                                                                           
                                                                                                                                                              
        buttons = [                                                                                                                                           
            # Row 0                                                                                                                                           
            ("xʸ", 0, 0, 1, 1, lambda: self._on_binary("pow"), "func"),                                                                                       
            ("log", 0, 1, 1, 1, lambda: self._on_unary("log"), "func"),                                                                                       
            ("ln", 0, 2, 1, 1, lambda: self._on_unary("ln"), "func"),                                                                                         
            ("eˣ", 0, 3, 1, 1, lambda: self._on_unary("exp"), "func"),                                                                                        
            ("CLx", 0, 4, 1, 1, self._on_clx, "func"),                                                                                                        
            # Row 1                                                                                                                                           
            ("√x", 1, 0, 1, 1, lambda: self._on_unary("sqrt"), "func"),                                                                                       
            ("arc", 1, 1, 1, 1, self._on_arc, "func"),                                                                                                        
            ("sin", 1, 2, 1, 1, lambda: self._on_unary("sin"), "func"),                                                                                       
            ("cos", 1, 3, 1, 1, lambda: self._on_unary("cos"), "func"),                                                                                       
            ("tan", 1, 4, 1, 1, lambda: self._on_unary("tan"), "func"),                                                                                       
            # Row 2                                                                                                                                           
            ("1/x", 2, 0, 1, 1, lambda: self._on_unary("inv"), "func"),                                                                                       
            ("x⇄y", 2, 1, 1, 1, self._on_swap, "func"),                                                                                                       
            ("R↓", 2, 2, 1, 1, self._on_rolldown, "func"),                                                                                                    
            ("STO", 2, 3, 1, 1, self._on_sto, "func"),                                                                                                        
            ("RCL", 2, 4, 1, 1, self._on_rcl, "func"),                                                                                                        
            # Row 3                                                                                                                                           
            ("ENTER", 3, 0, 1, 2, self._on_enter, "enter"),                                                                                                   
            ("CHS", 3, 2, 1, 1, self._on_chs, "func"),                                                                                                        
            ("EEX", 3, 3, 1, 1, self._on_eex, "func"),                                                                                                        
            ("CLR", 3, 4, 1, 1, self._on_clr, "func"),                                                                                                        
            # Row 4                                                                                                                                           
            ("−", 4, 0, 1, 1, lambda: self._on_binary("-"), "op"),                                                                                            
            ("7", 4, 1, 1, 1, lambda: self._on_digit("7"), "digit"),                                                                                          
            ("8", 4, 2, 1, 1, lambda: self._on_digit("8"), "digit"),                                                                                          
            ("9", 4, 3, 1, 1, lambda: self._on_digit("9"), "digit"),                                                                                          
            # Row 5                                                                                                                                           
            ("+", 5, 0, 1, 1, lambda: self._on_binary("+"), "op"),                                                                                            
            ("4", 5, 1, 1, 1, lambda: self._on_digit("4"), "digit"),                                                                                          
            ("5", 5, 2, 1, 1, lambda: self._on_digit("5"), "digit"),                                                                                          
            ("6", 5, 3, 1, 1, lambda: self._on_digit("6"), "digit"),                                                                                          
            # Row 6                                                                                                                                           
            ("×", 6, 0, 1, 1, lambda: self._on_binary("*"), "op"),                                                                                            
            ("1", 6, 1, 1, 1, lambda: self._on_digit("1"), "digit"),                                                                                          
            ("2", 6, 2, 1, 1, lambda: self._on_digit("2"), "digit"),                                                                                          
            ("3", 6, 3, 1, 1, lambda: self._on_digit("3"), "digit"),                                                                                          
            # Row 7                                                                                                                                           
            ("÷", 7, 0, 1, 1, lambda: self._on_binary("/"), "op"),                                                                                            
            ("0", 7, 1, 1, 1, lambda: self._on_digit("0"), "digit"),                                                                                          
            (".", 7, 2, 1, 1, self._on_decimal, "digit"),                                                                                                     
            ("π", 7, 3, 1, 1, self._on_pi, "func"),                                                                                                           
        ]                                                                                                                                                     
                                                                                                                                                              
        styles = {                                                                                                                                            
            "digit": (                                                                                                                                        
                "QPushButton { background: #2b2b2b; color: #eeeeee;"                                                                                          
                " font-size: 16px; border-radius: 6px; padding: 8px; }"                                                                                       
                "QPushButton:pressed { background: #444444; }"                                                                                                
            ),                                                                                                                                                
            "op": (                                                                                                                                           
                "QPushButton { background: #1f4e79; color: #ffffff;"                                                                                          
                " font-size: 16px; border-radius: 6px; padding: 8px; }"                                                                                       
                "QPushButton:pressed { background: #2a6aa0; }"                                                                                                
            ),                                                                                                                                                
            "func": (                                                                                                                                         
                "QPushButton { background: #3a3a3a; color: #ffb000;"                                                                                          
                " font-size: 14px; border-radius: 6px; padding: 8px; }"                                                                                       
                "QPushButton:pressed { background: #555555; }"                                                                                                
            ),                                                                                                                                                
            "enter": (                                                                                                                                        
                "QPushButton { background: #b35c00; color: #ffffff;"                                                                                          
                " font-size: 14px; border-radius: 6px; padding: 8px; }"                                                                                       
                "QPushButton:pressed { background: #d97706; }"                                                                                                
            ),                                                                                                                                                
        }                                                                                                                                                     
                                                                                                                                                              
        for text, r, c, rs, cs, handler, style in buttons:                                                                                                    
            btn = QPushButton(text)                                                                                                                           
            btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)                                                                                   
            btn.setStyleSheet(styles[style])                                                                                                                  
            btn.setFocusPolicy(Qt.NoFocus)                                                                                                                    
            btn.clicked.connect(handler)                                                                                                                      
            grid.addWidget(btn, r, c, rs, cs)                                                                                                                 
                                                                                                                                                              
        for i in range(5):                                                                                                                                    
            grid.setColumnStretch(i, 1)                                                                                                                       
        for i in range(8):                                                                                                                                    
            grid.setRowStretch(i, 1)                                                                                                                          
                                                                                                                                                              
    # ------------------------------------------------------------- stack ops                                                                                 
    def _lift(self):                                                                                                                                          
        self.stack[3] = self.stack[2]                                                                                                                         
        self.stack[2] = self.stack[1]                                                                                                                         
        self.stack[1] = self.stack[0]                                                                                                                         
                                                                                                                                                              
    def _drop(self):                                                                                                                                          
        self.stack[1] = self.stack[2]                                                                                                                         
        self.stack[2] = self.stack[3]                                                                                                                         
                                                                                                                                                              
    def _commit_entry(self):                                                                                                                                  
        if self.entering:                                                                                                                                     
            try:                                                                                                                                              
                self.stack[0] = float(self.entry)                                                                                                             
            except ValueError:                                                                                                                                
                self.stack[0] = 0.0                                                                                                                           
            self.entering = False                                                                                                                             
            self.entry = ""                                                                                                                                   
                                                                                                                                                              
    # ------------------------------------------------------------- handlers                                                                                  
    def _on_digit(self, d):                                                                                                                                   
        if not self.entering:                                                                                                                                 
            if self.lift_on_next_entry:                                                                                                                       
                self._lift()                                                                                                                                  
                self.lift_on_next_entry = False                                                                                                               
            self.entry = d                                                                                                                                    
            self.entering = True                                                                                                                              
        else:                                                                                                                                                 
            if self.entry.lstrip("-") == "0":                                                                                                                 
                sign = "-" if self.entry.startswith("-") else ""                                                                                              
                self.entry = sign + d                                                                                                                         
            else:                                                                                                                                             
                self.entry += d                                                                                                                               
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_decimal(self):                                                                                                                                    
        if not self.entering:                                                                                                                                 
            if self.lift_on_next_entry:                                                                                                                       
                self._lift()                                                                                                                                  
                self.lift_on_next_entry = False                                                                                                               
            self.entry = "0."                                                                                                                                 
            self.entering = True                                                                                                                              
        elif "." not in self.entry and "e" not in self.entry:                                                                                                 
            self.entry += "."                                                                                                                                 
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_enter(self):                                                                                                                                      
        self._commit_entry()                                                                                                                                  
        self._lift()                                                                                                                                          
        self.lift_on_next_entry = False                                                                                                                       
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_binary(self, op):                                                                                                                                 
        self._commit_entry()                                                                                                                                  
        y = self.stack[1]                                                                                                                                     
        x = self.stack[0]                                                                                                                                     
        if op == "+":                                                                                                                                         
            result = y + x                                                                                                                                    
        elif op == "-":                                                                                                                                       
            result = y - x                                                                                                                                    
        elif op == "*":                                                                                                                                       
            result = y * x                                                                                                                                    
        elif op == "/":                                                                                                                                       
            if x == 0:                                                                                                                                        
                result = float("inf") if y != 0 else float("nan")                                                                                             
            else:                                                                                                                                             
                result = y / x                                                                                                                                
        elif op == "pow":                                                                                                                                     
            try:                                                                                                                                              
                result = y ** x                                                                                                                               
            except (OverflowError, ValueError):                                                                                                               
                result = float("nan")                                                                                                                         
        else:                                                                                                                                                 
            result = x                                                                                                                                        
        self.stack[0] = result                                                                                                                                
        self._drop()                                                                                                                                          
        self.lift_on_next_entry = True                                                                                                                        
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_chs(self):                                                                                                                                        
        if self.entering:                                                                                                                                     
            if "e" in self.entry:                                                                                                                             
                mantissa, exp = self.entry.split("e", 1)                                                                                                      
                if exp.startswith("-"):                                                                                                                       
                    exp = exp[1:]                                                                                                                             
                else:                                                                                                                                         
                    exp = "-" + exp                                                                                                                           
                self.entry = mantissa + "e" + exp                                                                                                             
            elif self.entry.startswith("-"):                                                                                                                  
                self.entry = self.entry[1:]                                                                                                                   
            else:                                                                                                                                             
                self.entry = "-" + self.entry                                                                                                                 
        else:                                                                                                                                                 
            self.stack[0] = -self.stack[0]                                                                                                                    
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_clx(self):                                                                                                                                        
        self.entry = ""                                                                                                                                       
        self.entering = False                                                                                                                                 
        self.stack[0] = 0.0                                                                                                                                   
        self.lift_on_next_entry = False                                                                                                                       
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_clr(self):                                                                                                                                        
        self.stack = [0.0, 0.0, 0.0, 0.0]                                                                                                                     
        self.entry = ""                                                                                                                                       
        self.entering = False                                                                                                                                 
        self.lift_on_next_entry = False                                                                                                                       
        self.arc_mode = False                                                                                                                                 
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_backspace(self):                                                                                                                                  
        if self.entering:                                                                                                                                     
            self.entry = self.entry[:-1]                                                                                                                      
            if self.entry in ("", "-"):                                                                                                                       
                self.entry = ""                                                                                                                               
                self.entering = False                                                                                                                         
                self.stack[0] = 0.0                                                                                                                           
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_unary(self, func):                                                                                                                                
        self._commit_entry()                                                                                                                                  
        x = self.stack[0]                                                                                                                                     
        try:                                                                                                                                                  
            if func == "sqrt":                                                                                                                                
                result = math.sqrt(x) if x >= 0 else float("nan")                                                                                             
            elif func == "inv":                                                                                                                               
                result = 1.0 / x if x != 0 else float("inf")                                                                                                  
            elif func == "log":                                                                                                                               
                result = math.log10(x) if x > 0 else float("nan")                                                                                             
            elif func == "ln":                                                                                                                                
                result = math.log(x) if x > 0 else float("nan")                                                                                               
            elif func == "exp":                                                                                                                               
                result = math.exp(x)                                                                                                                          
            elif func == "sin":                                                                                                                               
                if self.arc_mode:                                                                                                                             
                    result = math.asin(x) if -1 <= x <= 1 else float("nan")                                                                                   
                else:                                                                                                                                         
                    result = math.sin(x)                                                                                                                      
            elif func == "cos":                                                                                                                               
                if self.arc_mode:                                                                                                                             
                    result = math.acos(x) if -1 <= x <= 1 else float("nan")                                                                                   
                else:                                                                                                                                         
                    result = math.cos(x)                                                                                                                      
            elif func == "tan":                                                                                                                               
                if self.arc_mode:                                                                                                                             
                    result = math.atan(x)                                                                                                                     
                else:                                                                                                                                         
                    result = math.tan(x)                                                                                                                      
            else:                                                                                                                                             
                result = x                                                                                                                                    
        except (ValueError, OverflowError):                                                                                                                   
            result = float("nan")                                                                                                                             
        self.stack[0] = result                                                                                                                                
        self.lift_on_next_entry = True                                                                                                                        
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_arc(self):                                                                                                                                        
        self.arc_mode = not self.arc_mode                                                                                                                     
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_swap(self):                                                                                                                                       
        self._commit_entry()                                                                                                                                  
        self.stack[0], self.stack[1] = self.stack[1], self.stack[0]                                                                                           
        self.lift_on_next_entry = False                                                                                                                       
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_rolldown(self):                                                                                                                                   
        self._commit_entry()                                                                                                                                  
        x = self.stack[0]                                                                                                                                     
        self.stack[0] = self.stack[1]                                                                                                                         
        self.stack[1] = self.stack[2]                                                                                                                         
        self.stack[2] = self.stack[3]                                                                                                                         
        self.stack[3] = x                                                                                                                                     
        self.lift_on_next_entry = False                                                                                                                       
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_sto(self):                                                                                                                                        
        self._commit_entry()                                                                                                                                  
        self.memory = self.stack[0]                                                                                                                           
        self.lift_on_next_entry = False                                                                                                                       
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_rcl(self):                                                                                                                                        
        if self.lift_on_next_entry:                                                                                                                           
            self._lift()                                                                                                                                      
        self.stack[0] = self.memory                                                                                                                           
        self.entering = False                                                                                                                                 
        self.entry = ""                                                                                                                                       
        self.lift_on_next_entry = False                                                                                                                       
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_eex(self):                                                                                                                                        
        if not self.entering:                                                                                                                                 
            if self.lift_on_next_entry:                                                                                                                       
                self._lift()                                                                                                                                  
                self.lift_on_next_entry = False                                                                                                               
            self.entry = "1e"                                                                                                                                 
            self.entering = True                                                                                                                              
        elif "e" not in self.entry:                                                                                                                           
            self.entry += "e"                                                                                                                                 
        self._update_display()                                                                                                                                
                                                                                                                                                              
    def _on_pi(self):                                                                                                                                         
        if not self.entering and self.lift_on_next_entry:                                                                                                     
            self._lift()                                                                                                                                      
        self.stack[0] = math.pi                                                                                                                               
        self.entering = False                                                                                                                                 
        self.entry = ""                                                                                                                                       
        self.lift_on_next_entry = False                                                                                                                       
        self._update_display()                                                                                                                                
                                                                                                                                                              
    # -------------------------------------------------------------- display                                                                                  
    def _format(self, n):                                                                                                                                     
        if isinstance(n, float):                                                                                                                              
            if math.isnan(n):                                                                                                                                 
                return "NaN"                                                                                                                                  
            if math.isinf(n):                                                                                                                                 
                return "∞" if n > 0 else "-∞"                                                                                                                 
            if n == 0:                                                                                                                                        
                return "0"                                                                                                                                    
        return f"{n:.10g}"                                                                                                                                    
                                                                                                                                                              
    def _update_display(self):                                                                                                                                
        if self.entering:                                                                                                                                     
            self.display.setText(self.entry if self.entry else "0")                                                                                           
        else:                                                                                                                                                 
            self.display.setText(self._format(self.stack[0]))                                                                                                 
                                                                                                                                                              
        t = self._format(self.stack[3])                                                                                                                       
        z = self._format(self.stack[2])                                                                                                                       
        y = self._format(self.stack[1])                                                                                                                       
        arc = "  [ARC]" if self.arc_mode else ""                                                                                                              
        self.stack_label.setText(f"T: {t}    Z: {z}    Y: {y}{arc}")                                                                                          
                                                                                                                                                              
    # ------------------------------------------------------------- keyboard                                                                                  
    def keyPressEvent(self, event):                                                                                                                           
        text = event.text()                                                                                                                                   
        key = event.key()                                                                                                                                     
                                                                                                                                                              
        if text.isdigit():                                                                                                                                    
            self._on_digit(text)                                                                                                                              
        elif text == ".":                                                                                                                                     
            self._on_decimal()                                                                                                                                
        elif key in (Qt.Key_Return, Qt.Key_Enter):                                                                                                            
            self._on_enter()                                                                                                                                  
        elif text == "+":                                                                                                                                     
            self._on_binary("+")                                                                                                                              
        elif text == "-":                                                                                                                                     
            self._on_binary("-")                                                                                                                              
        elif text == "*":                                                                                                                                     
            self._on_binary("*")                                                                                                                              
        elif text == "/":                                                                                                                                     
            self._on_binary("/")                                                                                                                              
        elif key == Qt.Key_Backspace:                                                                                                                         
            self._on_backspace()                                                                                                                              
        elif key == Qt.Key_Escape:                                                                                                                            
            self._on_clx()                                                                                                                                    
        else:                                                                                                                                                 
            super().keyPressEvent(event)                                                                                                                      
                                                                                                                                                              
                                                                                                                                                              
def main():                                                                                                                                                   
    app = QApplication(sys.argv)                                                                                                                              
    calc = RPNCalculator()                                                                                                                                    
    calc.show()                                                                                                                                               
    calc.setFocus()                                                                                                                                           
    if _PYSIDE6:                                                                                                                                              
        sys.exit(app.exec())                                                                                                                                  
    else:                                                                                                                                                     
        sys.exit(app.exec_())                                                                                                                                 
                                                                                                                                                              
                                                                                                                                                              
if __name__ == "__main__":                                                                                                                                    
    main()                                                                                                                                                    
                                                                                                                                                              


