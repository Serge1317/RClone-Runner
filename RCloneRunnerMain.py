#!/usr/bin/env python3

import tkinter as tk
import subprocess
import threading
import time

# --- Настройки ---
#COMMAND = "rclone sync /path/to/source remote:/path/to/destination -P"  # -P для прогресса

#commands for testing
#COMMAND = "bash -c 'echo Запуск; sleep 2; echo Ошибка >&2; exit 1'" #test errors
COMMAND = "bash -c 'for i in {1..5}; do echo Строка-$i; sleep 1; done'" #test a normal output

START_DELAY = 5
EXIT_DELAY = 7


class SyncController:

    def __init__(self, command, on_output, on_change_status, on_complete):
        self.command = command # запускаемая команда
        self.on_output = on_output              # callback для вывода строк
        self.on_change_status = on_change_status  # callback для обновления статуса
        self.on_complete = on_complete          # callback по завершению

        self._enabled_run_command = True
        self._enabled_countdown = True


    def start_countdown(self, seconds, message, on_finish, on_error = None):
        def run():
            try:
                for i in range(seconds, 0, -1):
                    if not self._enabled_countdown:
                        return
                    self.on_change_status(f"{message} {i} секунд...")
                    time.sleep(1)
                on_finish()
            except Exception as e:
                    on_error(f"Countdown error: {e}")

        threading.Thread(target=run, daemon=True).start()



    def disable_run_command(self):
        self._enabled_run_command = False

    def enable_run_command(self):
        self._enabled_run_command = True

    def enable_countdown(self):
        self._enabled_countdown = True

    def disable_countdown(self):
        self._enabled_countdown = False


        # --- выполнение команды ---
    def run_command(self):
        if not self._enabled_run_command:
            return
        
        self.on_change_status(message="Выполняется команда...")
        self.on_output(f"\n>>> Запуск: {self.command}\n\n")

        def run():   
            try:
                # subprocess нужен для запуска и взаимодействия с внешней программой
                process = subprocess.Popen(
                    self.command,
                    shell=True,
                    stdout=subprocess.PIPE, # перенаправляем стандортный вывод в python
                    stderr=subprocess.STDOUT, # объединяем ошибки и обычный вывод
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )

                for line in process.stdout:
                    self.on_output(line)
                process.wait()

                if process.returncode == 0:
                    self.on_complete(success=True)
                else:
                    self.on_complete(success=False)

            except Exception as e:
                self.on_output(f"\n[ОШИБКА] {e}\n")
                self.on_complete(success=False)

        threading.Thread(target=run, daemon=True).start()



class SyncUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Rclone Sync Launcher")
        self.root.geometry("600x400")

        self.label = tk.Label(root, text=f"Синхронизация начнется через {START_DELAY} секунд...", font=("Arial", 12))
        self.label.pack(pady=10)

        #text field for the outputs
        self.text = tk.Text(root, height=15, width=70, state="disabled", bg="#111", fg="#0f0", insertbackground="#0f0")
        self.text.pack(padx=10, pady=5)

        frame = tk.Frame(root)
        frame.pack(pady=10)

        #buttons
        self.btn_confirm = tk.Button(frame, text="Запустить", width=10, command=self.run_now)
        self.btn_confirm.grid(row=0, column=0, padx=10)

        self.btn_cancel = tk.Button(frame, text="Отмена", width=10, command=self.cancel)
        self.btn_cancel.grid(row=0, column=1, padx=10)

        self.controller = SyncController(
            command = COMMAND,
            on_output = self.append_text,
            on_change_status = self.update_status,
            on_complete = self.on_complete
        )

        self.controller.start_countdown(
            seconds = START_DELAY,
            message = "Синхронизация начнется через ",
            on_finish = self.exe_command,
            on_error= self.update_status
        )
       

    #label update
    def update_status(self, message):
        self.root.after(0, self.label.config(text = message))

    
    #updates field for the outputs
    def append_text(self, text):
        # Безопасное обновление Text из любого потока
        self.root.after(0, lambda: self._append_text(text))

    
    def _append_text(self, text):
        self.text.config(state="normal")
        self.text.insert(tk.END, text)
        self.text.see(tk.END)
        self.text.config(state="disabled")


    def exe_command(self):
        self.disable_buttons()
        self.controller.run_command()


    def disable_buttons(self):
        self.btn_confirm.config(state="disabled")
        self.btn_cancel.config(state="disabled")


    def enable_buttons(self):
        self.btn_confirm.config(state="normal")
        self.btn_cancel.config(state="normal")


    # confirm button
    def run_now(self):
        self.controller.disable_countdown()
        self.disable_buttons()
        self.controller.enable_run_command() 
        self.controller.run_command()


    #cancel button 
    def cancel(self):
        self.disable_buttons()
        self.controller.disable_run_command()
        self.controller.disable_countdown()
        self.label.config(text=f"Отменено пользователем.\n Выполнить комманду: {COMMAND}?")
        self.enable_buttons()


    def on_exit_delay(self):
        self.controller.enable_countdown()
        self.controller.start_countdown(
            seconds = EXIT_DELAY,
            message = "Приложение закроется через ",
            on_finish = self.root.destroy
        )


    # finishing logic
    # calls when the command is finished
    def on_complete(self, success):
        msg = "Все завершилось успешно." if success else "Произошла ошибка."
        self.update_status(msg)
        self.append_text(f"\n>>> {msg}\n")
        self.enable_buttons()
        self.on_exit_delay()



if __name__ == "__main__":
    root = tk.Tk()
    app = SyncUI(root)
    root.mainloop()

