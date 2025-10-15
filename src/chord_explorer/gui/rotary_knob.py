import math

import tkinter as tk


class RotaryKnob(tk.Frame):
    """A rotary knob widget implemented using a scale and visual circle."""
    
    def __init__(self, parent, label: str, values: list, default_index: int = 0, 
                 callback=None, **kwargs):
        # Set dark theme background for the knob widget frame
        kwargs.setdefault('bg', '#3a3a3a')
        super().__init__(parent, **kwargs)
        
        self.label = label
        self.values = values
        self.callback = callback
        self.current_index = default_index
        
        # Create label with dark theme styling
        self.label_widget = tk.Label(
            self, text=label, 
            font=('Segoe UI', 9, 'bold'), 
            fg='#e0e0e0',  # Light text
            bg='#3a3a3a'  # Dark widget background
        )
        self.label_widget.pack(pady=(0, 8))
        
        # Create visual knob (canvas circle) with dark background
        self.canvas = tk.Canvas(
            self, width=80, height=80, 
            bg='#4a4a4a', highlightthickness=0,  # Darker canvas background
            relief='flat'
        )
        self.canvas.pack()
        
        # Mouse drag variables
        self.dragging = False
        self.last_mouse_y = 0
        self.drag_sensitivity = 2.0  # Pixels per step
        
        # Bind mouse events for drag functionality
        self.canvas.bind("<Button-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        
        # Create scale (slider) - dark theme styling
        self.scale = tk.Scale(
            self, 
            from_=0, 
            to=len(values)-1, 
            orient=tk.HORIZONTAL,
            command=self._on_scale_change,
            length=60,
            width=8,
            showvalue=0,  # Hide the numeric value
            relief='flat',
            bg='#3a3a3a',  # Dark widget background
            troughcolor='#555555',  # Dark trough
            activebackground='#00aaff',  # Blue accent
            highlightthickness=0
        )
        self.scale.set(default_index)
        self.scale.pack(pady=(3, 0))
        
        # Current value label with dark theme styling
        self.value_label = tk.Label(
            self, text=str(values[default_index]), 
            font=('Segoe UI', 8, 'normal'), 
            fg='#b0b0b0',  # Lighter gray for secondary text
            bg='#3a3a3a',  # Dark widget background
            wraplength=80
        )
        self.value_label.pack(pady=(5, 0))
        
        # Draw initial knob
        self._draw_knob()
        
    def _on_scale_change(self, value):
        """Handle scale changes."""
        self.current_index = int(value)
        self._draw_knob()
        self.value_label.config(text=str(self.values[self.current_index]))
        
        if self.callback:
            self.callback(self.values[self.current_index])
    
    def _on_mouse_down(self, event):
        """Handle mouse button press on canvas."""
        self.dragging = True
        self.last_mouse_y = event.y
        self.canvas.config(cursor="sb_v_double_arrow")  # Vertical resize cursor
    
    def _on_mouse_drag(self, event):
        """Handle mouse drag on canvas."""
        if not self.dragging:
            return
        
        # Calculate vertical movement (up = negative, down = positive)
        delta_y = event.y - self.last_mouse_y
        self.last_mouse_y = event.y
        
        # Convert mouse movement to knob steps
        # Moving up (negative delta_y) increases value, moving down decreases
        steps = -delta_y / self.drag_sensitivity
        
        # Update current index
        new_index = self.current_index + steps
        new_index = max(0, min(len(self.values) - 1, new_index))  # Clamp to valid range
        
        # Only update if index actually changed
        if int(new_index) != self.current_index:
            self.current_index = int(new_index)
            self.scale.set(self.current_index)  # Update scale to match
            self._draw_knob()
            self.value_label.config(text=str(self.values[self.current_index]))
            
            if self.callback:
                self.callback(self.values[self.current_index])
    
    def _on_mouse_up(self, event):
        """Handle mouse button release."""
        self.dragging = False
        self.canvas.config(cursor="")  # Reset cursor
    
    def _draw_knob(self):
        """Draw the modern visual knob indicator."""
        self.canvas.delete("all")
        
        center_x, center_y = 40, 40
        outer_radius = 28
        inner_radius = 22
        
        # Draw shadow (offset circle for depth)
        shadow_offset = 2
        self.canvas.create_oval(
            center_x - outer_radius + shadow_offset, 
            center_y - outer_radius + shadow_offset,
            center_x + outer_radius + shadow_offset, 
            center_y + outer_radius + shadow_offset,
            fill='#cccccc', outline='', width=0
        )
        
        # Draw outer rim with gradient effect (multiple circles) - darker rim
        rim_colors = ['#666666', '#777777', '#888888', '#999999']
        for i, color in enumerate(rim_colors):
            r = outer_radius - i
            self.canvas.create_oval(
                center_x - r, center_y - r,
                center_x + r, center_y + r,
                fill=color, outline='', width=0
            )
        
        # Draw main knob body with metallic gradient - lighter body
        knob_colors = ['#f0f0f0', '#e0e0e0', '#d0d0d0', '#c0c0c0']
        for i, color in enumerate(knob_colors):
            r = inner_radius - i * 2
            if r > 0:
                self.canvas.create_oval(
                    center_x - r, center_y - r,
                    center_x + r, center_y + r,
                    fill=color, outline='', width=0
                )
        
        # Calculate indicator position
        progress = self.current_index / (len(self.values) - 1) if len(self.values) > 1 else 0
        knob_angle = -135 + (progress * 270)  # -135° to +135° range
        angle = knob_angle - 90  # Rotate coordinate system
        angle_rad = math.radians(angle)
        
        # Draw progress arc (halo ring)
        if progress > 0:
            # We want: start at -135° and fill clockwise to current position
            # Problem: tkinter positive extent goes counter-clockwise
            # Solution: use negative extent to go clockwise
            
            # Convert our -135° start angle to tkinter coordinates
            # Back to original conversion: add 90°
            start_angle_tk = (-135 + 360) % 360  # 315° in tkinter
            
            # To fill clockwise from -135°, we need negative extent
            # The amount to fill is progress * 270°, but negative for clockwise
            filled_extent = -(progress * 270)  # Negative for clockwise
            
            self.canvas.create_arc(
                center_x - outer_radius + 3, center_y - outer_radius + 3,
                center_x + outer_radius - 3, center_y + outer_radius - 3,
                start=start_angle_tk, extent=filled_extent,
                outline='#00aaff', width=3, style='arc'
            )
        
        # Draw indicator dot
        indicator_radius = inner_radius - 6
        dot_x = center_x + indicator_radius * math.cos(angle_rad)
        dot_y = center_y + indicator_radius * math.sin(angle_rad)
        dot_size = 3
        
        # Indicator dot with glow effect
        self.canvas.create_oval(
            dot_x - dot_size - 1, dot_y - dot_size - 1,
            dot_x + dot_size + 1, dot_y + dot_size + 1,
            fill='#66ccff', outline='', width=0
        )
        self.canvas.create_oval(
            dot_x - dot_size, dot_y - dot_size,
            dot_x + dot_size, dot_y + dot_size,
            fill='#00aaff', outline='#ffffff', width=1
        )
        
        # Draw center highlight
        self.canvas.create_oval(
            center_x - 3, center_y - 3,
            center_x + 3, center_y + 3,
            fill='#ffffff', outline='#cccccc', width=1
        )
    
    def get_value(self):
        """Get the current selected value."""
        return self.values[self.current_index]
    
    def set_value(self, value):
        """Set the knob to a specific value."""
        if value in self.values:
            index = self.values.index(value)
            self.scale.set(index)
            self._on_scale_change(str(index))
