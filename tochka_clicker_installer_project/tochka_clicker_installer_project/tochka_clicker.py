import tkinter as tk
from tkinter import ttk, messagebox
import threading

try:
    import pyautogui
    from pynput import mouse, keyboard
except ImportError:
    pyautogui = None
    mouse = None
    keyboard = None


class ClickerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Точечный кликер")
        self.root.geometry("680x520")
        self.root.minsize(620, 440)

        self.points = []
        self.running = threading.Event()
        self.worker = None
        self.capture_pending = False
        self.listener = None
        self.hotkey_listener = None

        self._build_ui()
        self._start_listeners()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        ttk.Label(main, text="Последовательность кликов",
                  font=("Segoe UI", 15, "bold")).pack(anchor="w")
        ttk.Label(main, text="Добавь точки на экране и задай паузу после каждого клика.").pack(anchor="w", pady=(2, 10))

        columns = ("number", "x", "y", "interval")
        self.table = ttk.Treeview(main, columns=columns, show="headings", height=11)
        for col, title, width in [
            ("number", "№", 45), ("x", "X", 90), ("y", "Y", 90),
            ("interval", "Пауза после клика (сек.)", 210)
        ]:
            self.table.heading(col, text=title)
            self.table.column(col, width=width, anchor="center")
        self.table.pack(fill="both", expand=True)

        controls = ttk.Frame(main)
        controls.pack(fill="x", pady=8)
        ttk.Button(controls, text="Добавить точку с экрана", command=self.capture_point).pack(side="left")
        ttk.Button(controls, text="Изменить паузу", command=self.edit_interval).pack(side="left", padx=6)
        ttk.Button(controls, text="Удалить точку", command=self.delete_point).pack(side="left")

        settings = ttk.LabelFrame(main, text="Настройки запуска", padding=8)
        settings.pack(fill="x", pady=5)
        ttk.Label(settings, text="Количество циклов (0 = бесконечно):").grid(row=0, column=0, sticky="w")
        self.cycles_var = tk.StringVar(value="0")
        ttk.Entry(settings, textvariable=self.cycles_var, width=10).grid(row=0, column=1, padx=8, sticky="w")
        ttk.Label(settings, text="Кнопка мыши:").grid(row=0, column=2, padx=(18, 4), sticky="w")
        self.button_var = tk.StringVar(value="left")
        ttk.Combobox(settings, textvariable=self.button_var, values=("left", "right"),
                     state="readonly", width=9).grid(row=0, column=3, sticky="w")

        actions = ttk.Frame(main)
        actions.pack(fill="x", pady=(10, 4))
        self.start_button = ttk.Button(actions, text="▶ Запустить (F6)", command=self.start)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(actions, text="■ Остановить (F6)", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=8)

        self.status_var = tk.StringVar(value="Готов к работе")
        ttk.Label(main, textvariable=self.status_var, foreground="#245c9c").pack(anchor="w", pady=(5, 0))
        ttk.Label(main,
                  text="F6 запускает или останавливает кликер. Перемещение мыши в левый верхний угол также аварийно останавливает клики.",
                  wraplength=640).pack(anchor="w", pady=(8, 0))

    def _start_listeners(self):
        if mouse:
            self.listener = mouse.Listener(on_click=self._on_click)
            self.listener.daemon = True
            self.listener.start()
        if keyboard:
            self.hotkey_listener = keyboard.Listener(on_press=self._on_key)
            self.hotkey_listener.daemon = True
            self.hotkey_listener.start()

    def _on_click(self, x, y, button, pressed):
        if pressed and self.capture_pending:
            self.capture_pending = False
            self.root.after(0, lambda: self._add_point(int(x), int(y)))

    def _on_key(self, key):
        if key == keyboard.Key.f6:
            self.root.after(0, self.toggle)

    def capture_point(self):
        if self.running.is_set():
            messagebox.showwarning("Кликер запущен", "Сначала останови кликер.")
            return
        self.capture_pending = True
        self.status_var.set("Кликни левой кнопкой мыши в нужную точку экрана…")

    def _add_point(self, x, y):
        self.points.append({"x": x, "y": y, "interval": 1.0})
        self._refresh_table()
        self.status_var.set(f"Добавлена точка: X={x}, Y={y}")

    def _refresh_table(self):
        for item in self.table.get_children():
            self.table.delete(item)
        for i, point in enumerate(self.points):
            self.table.insert("", "end", iid=str(i),
                              values=(i + 1, point["x"], point["y"], f'{point["interval"]:g}'))

    def _selected_index(self):
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo("Выбор точки", "Сначала выбери точку в списке.")
            return None
        return int(selected[0])

    def edit_interval(self):
        if self.running.is_set():
            messagebox.showwarning("Кликер запущен", "Останови кликер перед изменением настроек.")
            return
        index = self._selected_index()
        if index is None:
            return
        dialog = tk.Toplevel(self.root)
        dialog.title("Изменить паузу")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        ttk.Label(dialog, text="Пауза после этого клика (секунды):").pack(padx=14, pady=(14, 5))
        value = tk.StringVar(value=str(self.points[index]["interval"]))
        entry = ttk.Entry(dialog, textvariable=value, width=18)
        entry.pack(padx=14, pady=5)
        entry.focus_set()

        def save():
            try:
                interval = float(value.get().replace(",", "."))
                if not 0 <= interval <= 86400:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Некорректное значение", "Введи число от 0 до 86400 секунд.")
                return
            self.points[index]["interval"] = interval
            self._refresh_table()
            dialog.destroy()

        ttk.Button(dialog, text="Сохранить", command=save).pack(pady=(5, 14))
        entry.bind("<Return>", lambda event: save())

    def delete_point(self):
        if self.running.is_set():
            messagebox.showwarning("Кликер запущен", "Останови кликер перед удалением точки.")
            return
        index = self._selected_index()
        if index is not None:
            del self.points[index]
            self._refresh_table()
            self.status_var.set("Точка удалена")

    def start(self):
        if pyautogui is None:
            messagebox.showerror("Ошибка", "Не удалось загрузить компоненты программы.")
            return
        if self.running.is_set():
            return
        if not self.points:
            messagebox.showwarning("Нет точек", "Добавь хотя бы одну точку на экране.")
            return
        try:
            cycles = int(self.cycles_var.get())
            if cycles < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Количество циклов должно быть целым числом от 0.")
            return
        self.cycles = cycles
        self.running.set()
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.status_var.set("Кликер работает…")
        self.worker = threading.Thread(target=self._click_loop, daemon=True)
        self.worker.start()

    def _pause_interruptibly(self, seconds):
        # Event.wait() returns immediately while the running event is set.
        # Sleep in short slices so Stop remains responsive.
        import time
        end = time.monotonic() + seconds
        while self.running.is_set():
            remaining = end - time.monotonic()
            if remaining <= 0:
                return
            self.running.wait(0.05) if False else time.sleep(min(0.05, remaining))

    def _click_loop(self):
        completed = 0
        try:
            while self.running.is_set() and (self.cycles == 0 or completed < self.cycles):
                for point in list(self.points):
                    if not self.running.is_set():
                        break
                    pyautogui.click(x=point["x"], y=point["y"], button=self.button_var.get())
                    self._pause_interruptibly(point["interval"])
                else:
                    completed += 1
                    continue
                break
        except pyautogui.FailSafeException:
            self.root.after(0, lambda: self.status_var.set("Аварийная остановка: мышь в левом верхнем углу"))
        except Exception as exc:
            self.root.after(0, lambda e=str(exc): messagebox.showerror("Ошибка клика", e))
        finally:
            self.running.clear()
            self.root.after(0, self._finished)

    def _finished(self):
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        if self.status_var.get() == "Кликер работает…":
            self.status_var.set("Остановлен")

    def stop(self):
        self.running.clear()
        self.status_var.set("Остановка…")

    def toggle(self):
        self.stop() if self.running.is_set() else self.start()

    def close(self):
        self.running.clear()
        self.capture_pending = False
        if self.listener:
            self.listener.stop()
        if self.hotkey_listener:
            self.hotkey_listener.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ClickerApp(root)
    root.mainloop()
