import sys
import os
import shutil
import tkinter as tk
from tkinter import messagebox
from ttkbootstrap import ttk, Style
os.environ['TK_SILENCE_DEPRECATION'] = '1'
def openingscreen():
    print("=========================================================")
    print("_______________Welcome to ADDfocus tool__________________")
    print("=========================================================")
    print("Please select one of the following options to continue")
    print("1.Learn about ADHD")
    print("2.Goals bullet journal")
    print("3.Pomodoro Timer")
    print("4.Session To do list")
    print("5.Sources used")
    print("6.Leave tool")
    print("=========================================================")
    print()
openingscreen()
s=int(input("Enter option:"))
if s==1:
    print("Let's learn about ADHD")
    print("Please select one of the following options to continue:")
    print("1.Symptoms of ADHD")
    print("2.Common issues with ADHD")
    print("3.How to tackle ADHD")
    e=int(input("Enter your choice:"))
    if e==1:
        f=open("ADHDsymp.txt","r")
        m=f.read()
        print(m)
    elif e==2:
        f=open("ADHDiss.txt","r")
        p=f.read()
        print(p)
    elif e==3:
        f=open("ADHDhelp.txt","r")
        h=f.read()
        print(h)
    else:
        print("please enter valid option")
elif s==2:    
    def leave():
        sys.exit("You are leaving time bullet journal")
    def read():
        try:
            file_name = input("Enter your journal name: ")
            target = open(file_name, "r")
            readfile = target.read()
            print(readfile)
        except Exception as e:
            print("There was a problem: %s" % (e))
    def delete():
        file_name = input("Enter your journal name: ")
        try:
            os.unlink(file_name)
        except Exception as e:
            print("There was a problem: %s" % (e))
    def write():
        try:
            print("Type the journal name,then goals for the session,on next line type menu to save and return to the main menu")
            file_name = input("Enter your journal name: ")
            target = open(file_name, "a")
            while True:
                append = input()
                target.write(append)
                target.write("\n")
                if append.lower() == "menu":
                    break
        except Exception as e:
            print("There was a problem: %s" % (e))
    def rename():
        try:
            file_name = input("Enter current journal name: ")
            new = input("Enter new journal name: ")
            shutil.move(file_name, new)
        except Exception as e:
            print("There was a problem: %s" % (e))
    while True:
        print("===================================================")
        print("                 BULLET JOURNAL")
        print("===================================================")
        print("Options: \n write - write your goals\n read - read your goals from previous session\n exit - exit journal\n delete - delete journal entry\n rename - rename journal entry")
        do = input("Today, I'd like to: ")
        if do.lower() == "write":
            write()
        elif do.lower() == "read":
            read()
        elif do.lower() == "delete":
            delete()
        elif do.lower() == "exit":
            leave()
        elif do.lower() == "rename":
            rename()
        print("===================================================")
elif s==3:
        work_t = 25 * 60
        short_t = 5 * 60
        long_t = 15 * 60
        class PomodoroTimer:
            def __init__(self):
                self.root = tk.Tk()
                self.root.geometry("200x200")
                self.root.title("Pomodoro Timer")
                self.style = Style(theme="simplex")
                self.style.theme_use()

                self.timer_label = tk.Label(self.root, text="", font=("TkDefaultFont", 40))
                self.timer_label.pack(pady=20)

                self.start_button = ttk.Button(self.root, text="Start", command=self.start_timer)
                self.start_button.pack(pady=5)

                self.stop_button = ttk.Button(self.root, text="Stop", command=self.stop_timer, state=tk.DISABLED)
                self.stop_button.pack(pady=5)

                self.work_time, self.break_time = work_t, short_t
                self.is_work_time, self.pomodoros_completed, self.is_running = True, 0, False

                self.root.mainloop()

            def start_timer(self):
                self.start_button.config(state=tk.DISABLED)
                self.stop_button.config(state=tk.NORMAL)
                self.is_running = True
                self.update_timer()

            def stop_timer(self):
                self.start_button.config(state=tk.NORMAL)
                self.stop_button.config(state=tk.DISABLED)
                self.is_running = False

            def update_timer(self):
                if self.is_running:
                    if self.work_time:
                        self.work_time -= 1
                        if self.work_time == 0:
                            self.is_work_time = False
                            self.pomodoros_completed += 1
                            self.break_time = long_t if self.pomodoros_completed % 4 == 0 else short_t
                            messagebox.showinfo(
                                "Great job!" if self.pomodoros_completed % 4 == 0 else "Good job!",
                                "Take a long break and rest your mind." if self.pomodoros_completed % 4 == 0
                                else "Take a short break and stretch your legs!"
                            )
                    else:
                        self.break_time -= 1
                        if self.break_time == 0:
                            self.is_work_time, self.work_time = True, work_t
                            messagebox.showinfo("Work Time", "Get back to work!")

                    minutes, seconds = divmod(self.work_time if self.is_work_time else self.break_time, 60)
                    self.timer_label.config(text="{:02d}:{:02d}".format(minutes, seconds))
                    self.root.after(1000, self.update_timer)

        PomodoroTimer()
elif s==4:
        tasks = []
        def add_task(task, due_d):
            tasks.append({"task": task, "due_date": due_d, "completed": False})
            print(f"Task '{task}' with due date '{due_d}' has been added to the list.")

        def view_all_tasks():
            print("\nAll Tasks:")
            for index, task in enumerate(tasks):
                print(f"{index + 1}. {task['task']} (Due: {task['due_date']}), Completed: {'Yes' if task['completed'] else 'No'}")

        def mark_as_completed(task_index):
            try:
                task = tasks[task_index - 1]
                task["completed"] = True
                print(f"Task '{task['task']}' has been marked as completed.")
            except IndexError:
                print(f"Invalid task index: {task_index}")

        def remove_task(task_index):
            try:
                task = tasks.pop(task_index - 1)
                print(f"Task '{task['task']}' has been removed from the list.")
            except IndexError:
                print(f"Invalid task index: {task_index}")

        while True:
            print("\nTo-Do List:")
            print("1. Add a task")
            print("2. View all tasks")
            print("3. Mark a task as completed")
            print("4. Remove a task")
            print("5. Quit")

            user_input = input("Enter your choice: ")
            if user_input == "1":
                task = input("Enter task: ")
                due_d = input("Enter due date: ")
                add_task(task, due_d)
            elif user_input == "2":
                view_all_tasks()
            elif user_input == "3":
                task_index = int(input("Enter task index: "))
                mark_as_completed(task_index)
            elif user_input == "4":
                task_index = int(input("Enter task index: "))
                remove_task(task_index)
            elif user_input == "5":
                break
            else:
                print(f"Invalid choice: {user_input}")

        print("Goodbye!")
elif s==5:
    def ack():
        f=open("acknowledgements.txt","r")
        


elif s==6:
    sys.exit("You are leaving ADDfocus tool.")
else:
    print("Invalid choice entered")

