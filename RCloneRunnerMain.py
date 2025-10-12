#!/usr/bin/env python3

import tkinter as tk
import subprocess
import threading
import time

# --- Настройки ---
#COMMAND = "rclone sync /path/to/source remote:/path/to/destination -P"  # -P для прогресса
COMMAND = "bash -c 'for i in {1..4}; do echo Строка-$i; sleep 1; done'"
COUNTDOWN_START = 5
EXIT_DELAY = 5


class SyncApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Rclone Sync Launcher")
        self.root.geometry("600x400")

        self.countdown_time = COUNTDOWN_START
        self.running = True
        self.process = None

        # --- UI элементы ---
        self.label = tk.Label(root, text=f"Синхронизация начнется через {COUNTDOWN_START} секунд...", font=("Arial", 12))
        self.label.pack(pady=10)

        self.text = tk.Text(root, height=15, width=70, state="disabled", bg="#111", fg="#0f0", insertbackground="#0f0")
        self.text.pack(padx=10, pady=5)

        frame = tk.Frame(root)
        frame.pack(pady=10)

        self.yes_button = tk.Button(frame, text="Да", width=10, command=self.run_now)
        self.yes_button.grid(row=0, column=0, padx=10)

        self.no_button = tk.Button(frame, text="Нет", width=10, command=self.cancel)
        self.no_button.grid(row=0, column=1, padx=10)

        # --- старт обратного отсчета ---
        self.update_countdown()

    # --- обновление обратного отсчета ---
    def update_countdown(self):
        if not self.running:
            return
        if self.countdown_time > 0:
            self.label.config(text=f"Синхронизация начнется через {self.countdown_time} секунд...")
            self.countdown_time -= 1
            self.root.after(1000, self.update_countdown)
        else:
            self.run_command()

    def run_now(self):
        self.running = False
        self.run_command()

    def cancel(self):
        self.running = False
        self.label.config(text="Отменено пользователем.")
        self.disable_buttons()

    def disable_buttons(self):
        self.yes_button.config(state="disabled")
        self.no_button.config(state="disabled")

    # --- выполнение команды ---
    def run_command(self):
        self.disable_buttons()
        self.label.config(text="Выполняется команда...")
        self.append_text(f"\n>>> Запуск: {COMMAND}\n\n")

        def run():
            try:
                # subprocess нужен для запуска и взаимодействия с внешней программой
                self.process = subprocess.Popen(
                    COMMAND,
                    shell=True,
                    stdout=subprocess.PIPE, # перенаправляем стандортный вывод в python
                    stderr=subprocess.STDOUT, # объединяем ошибки и обячный поток
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )

                for line in self.process.stdout:
                    self.append_text(line)

                self.process.wait()
                if self.process.returncode == 0:
                    self.on_complete(success=True)
                else:
                    self.on_complete(success=False)

            except Exception as e:
                self.append_text(f"\n[ОШИБКА] {e}\n")
                self.on_complete(success=False)

        threading.Thread(target=run, daemon=True).start()

    def append_text(self, text):
        self.text.config(state="normal")
        self.text.insert(tk.END, text)
        self.text.see(tk.END)
        self.text.config(state="disabled")

    # --- по завершению ---
    def on_complete(self, success=True):
        msg = "Все завершилось успешно." if success else "Произошла ошибка при выполнении."
        self.label.config(text=msg)
        self.append_text(f"\n>>> {msg}\n")

        time.sleep(EXIT_DELAY)
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = SyncApp(root)
    root.mainloop()
