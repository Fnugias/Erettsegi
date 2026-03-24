
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import random
import time
import datetime
import csv
import glob

SCORES_FILE = "scores.json"
CSV_FILE = "reszletes_eredmenyek.csv"
JSON_GLOB = "kerdesek_*.json"



def find_json_files(pattern=JSON_GLOB):
    return sorted(glob.glob(pattern))


def load_questions_from_files(file_list):

    merged = {}
    for filepath in file_list:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            continue

        if not isinstance(data, dict):
            continue
        for subject, topics in data.items():
            if subject not in merged:
                merged[subject] = {}
            if not isinstance(topics, dict):
                continue
            for topic, qlist in topics.items():
                if not isinstance(qlist, list):
                    continue
                converted = []
                for item in qlist:
                    if isinstance(item, dict):
                        q = item.get('question') or item.get('szoveg') or ''
                        opts = item.get('options') or item.get('valaszok') or []
                        ans = item.get('answer') or item.get('helyes')
                    elif isinstance(item, (list, tuple)) and len(item) >= 3:
                        q = item[0]
                        opts = list(item[1])
                        ans = item[2]
                    else:
                        continue

                    if not isinstance(opts, list) or len(opts) < 2:
                        continue

                    try:
                        ans_int = int(ans)
                    except Exception:
                        ans_int = 1

                    
                    if 1 <= ans_int <= len(opts):
                        pass
                    elif 0 <= ans_int < len(opts):
                        ans_int = ans_int + 1
                    else:
                        ans_int = 1

                    converted.append((q, opts, ans_int))

                random.shuffle(converted)
                merged[subject].setdefault(topic, []).extend(converted)
    return merged


def fallback_questions():
    return {
        'Matematika': {
            'Algebra': [
                ("Mennyi 7 * 8?", ["54", "56", "64", "58"], 2),
                ("Oldd meg: 3x = 12", ["2", "3", "4", "6"], 3)
            ],
            'Geometria': [
                ("Hany fokos a teljes kor?", ["90", "180", "360", "270"], 3)
            ]
        },
        'Tortenelem': {
            'Vilaghaboru': [
                ("Mikor kezdodott az I. vilaghaboru?", ["1912", "1914", "1916", "1918"], 2)
            ]
        }
    }


def load_scores():
    if os.path.exists(SCORES_FILE):
        try:
            with open(SCORES_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []
    return []


class QuizApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Quiz App')
        self.geometry('1000x700')
        self.minsize(900, 600)

        
        self.bg_color = '#1e1e1e'
        self.panel_color = '#252526'
        self.fg_color = '#ffffff'
        self.accent = '#0a84ff'
        self.configure(bg=self.bg_color)

        self.style = ttk.Style()
        try:
            self.style.theme_use('clam')
        except Exception:
            pass
        self.style.configure('TFrame', background=self.bg_color)
        self.style.configure('Card.TFrame', background=self.panel_color, relief='flat')
        self.style.configure('TLabel', background=self.bg_color, foreground=self.fg_color, font=(None, 12))
        self.style.configure('Header.TLabel', font=(None, 20, 'bold'))

        
        files = find_json_files()
        if files:
            loaded = load_questions_from_files(files)
            if loaded:
                self.questions = loaded
                self.files_loaded = True
            else:
                self.questions = fallback_questions()
                self.files_loaded = False
        else:
            self.questions = fallback_questions()
            self.files_loaded = False

        self.username = 'Anonim'
        self.current_questions = []
        self.q_index = 0
        self.score = 0
        self.details = []
        self.start_time = 0
        self.q_start = 0
        self.time_limit = 30  
        self.timer_job = None


        self.container = ttk.Frame(self, style='TFrame')
        self.container.pack(fill='both', expand=True)


        self.sidebar = ttk.Frame(self.container, width=240, style='Card.TFrame')
        self.sidebar.pack(side='left', fill='y')
        self.sidebar.pack_propagate(False)


        self.main_panel = ttk.Frame(self.container, style='TFrame')
        self.main_panel.pack(side='left', fill='both', expand=True, padx=20, pady=20)

        self.build_sidebar()
        self.show_home(fade=False)


    def build_sidebar(self):
        hdr = ttk.Label(self.sidebar, text='Menu', style='Header.TLabel')
        hdr.pack(pady=(20,10))

        self.name_label = ttk.Label(self.sidebar, text='User: Anonim')
        self.name_label.pack(pady=5)

        btn_home = ttk.Button(self.sidebar, text='Fomenu', command=lambda: self.show_home())
        btn_home.pack(fill='x', padx=10, pady=6)
        btn_setup = ttk.Button(self.sidebar, text='Beallitas / Inditas', command=lambda: self.show_setup())
        btn_setup.pack(fill='x', padx=10, pady=6)
        btn_results = ttk.Button(self.sidebar, text='Eredmenyek', command=lambda: self.show_results())
        btn_results.pack(fill='x', padx=10, pady=6)


        btn_load = ttk.Button(self.sidebar, text='Fajlok betoltese', command=self.reload_files)
        btn_load.pack(fill='x', padx=10, pady=6)

    def reload_files(self):
        files = find_json_files()
        if not files:
            messagebox.showinfo('Info', 'Nem talalhato kerdesfajl a mappaban.')
            return
        loaded = load_questions_from_files(files)
        if not loaded:
            messagebox.showwarning('Figyelem', 'A talalt fajlok nem tartalmaztak olvashato kerdeseket.')
        else:
            self.questions = loaded
            self.files_loaded = True
            messagebox.showinfo('Info', f'Betoltve: {len(files)} fajl')
        self.show_setup()


    def clear_main(self):
        if self.timer_job:
            try:
                self.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None
        for w in self.main_panel.winfo_children():
            w.destroy()

    def fade_to(self, target_fn):
        try:
            steps = 8
            delay = 12
            def fade_out(i=steps):
                if i <= 0:
                    target_fn()
                    fade_in(0)
                    return
                a = 1.0 * i / steps
                try:
                    self.attributes('-alpha', a)
                except Exception:
                    pass
                self.after(delay, lambda: fade_out(i-1))
            def fade_in(i):
                if i >= steps:
                    try:
                        self.attributes('-alpha', 1.0)
                    except Exception:
                        pass
                    return
                a = 1.0 * i / steps
                try:
                    self.attributes('-alpha', a)
                except Exception:
                    pass
                self.after(delay, lambda: fade_in(i+1))
            fade_out()
        except Exception:
            target_fn()


    def show_home(self, fade=True):
        if fade:
            self.fade_to(lambda: self.show_home(fade=False))
            return
        self.clear_main()
        lbl = ttk.Label(self.main_panel, text='Quiz App', style='Header.TLabel')
        lbl.pack(pady=20)
        ttk.Label(self.main_panel, text='Add meg a neved:').pack()
        self.name_entry = ttk.Entry(self.main_panel)
        self.name_entry.pack(pady=6)
        ttk.Button(self.main_panel, text='Nev beallitasa', command=self.apply_name).pack(pady=6)
        ttk.Separator(self.main_panel, orient='horizontal').pack(fill='x', pady=12)
        ttk.Label(self.main_panel, text='Gyors muveletek:').pack()
        ttk.Button(self.main_panel, text='Start - Beallitas', command=self.show_setup).pack(pady=6)

    def apply_name(self):
        name = self.name_entry.get().strip()
        if name:
            self.username = name
            self.name_label.config(text=f'User: {self.username}')
            messagebox.showinfo('Info', f'Nev beallitva: {self.username}')

    
    def show_setup(self):
        
        files = find_json_files()
        if files:
            loaded = load_questions_from_files(files)
            if loaded:
                self.questions = loaded
                self.files_loaded = True
            else:
                
                messagebox.showwarning('Figyelem', 'A talalt fajlok nem tartalmaztak olvashato kerdeseket. A korabbi adatok lesznek hasznalva.')
        else:
            
            pass
        self.fade_to(lambda: self._show_setup())

    def _show_setup(self):
        self.clear_main()
        ttk.Label(self.main_panel, text='Beallitas es inditas', style='Header.TLabel').pack(pady=10)

       
        subjects = sorted(self.questions.keys())
        ttk.Label(self.main_panel, text='Valassz tantargyat:').pack()
        self.subject_combo = ttk.Combobox(self.main_panel, values=subjects, state='readonly')
        self.subject_combo.pack(pady=6)
        self.subject_combo.bind('<<ComboboxSelected>>', self.on_subject_selected)

      
        ttk.Label(self.main_panel, text='Valassz temat:').pack()
        self.topic_combo = ttk.Combobox(self.main_panel, values=[], state='readonly', width=60)
        self.topic_combo.pack(pady=6)

        ttk.Label(self.main_panel, text='Kerdesek szama (ures = osszes):').pack()
        self.num_spin = ttk.Spinbox(self.main_panel, from_=1, to=999)
        self.num_spin.pack(pady=6)

        ttk.Label(self.main_panel, text='Idokeret kerdesenkent (mp):').pack()
        self.time_spin = ttk.Spinbox(self.main_panel, from_=5, to=300)
        self.time_spin.set(str(self.time_limit))
        self.time_spin.pack(pady=6)

        ttk.Button(self.main_panel, text='Inditas', command=self.start_quiz).pack(pady=12)
        ttk.Button(self.main_panel, text='Vissza', command=lambda: self.show_home()).pack()

        
        if subjects:
            self.subject_combo.current(0)
            self.on_subject_selected()

    def on_subject_selected(self, event=None):
        subj = self.subject_combo.get()
        if not subj:
            self.topic_combo['values'] = []
            return
        topic_list = []
        self.topic_map = {}
        for t in sorted(self.questions.get(subj, {}).keys()):
            count = len(self.questions[subj][t])
            disp = f"{t} ({count} kerdes)"
            topic_list.append(disp)
            self.topic_map[disp] = (subj, t)
        self.topic_combo['values'] = topic_list
        if topic_list:
            self.topic_combo.current(0)

    def start_quiz(self):
        subj = self.subject_combo.get()
        disp_topic = self.topic_combo.get()
        if not subj or not disp_topic:
            messagebox.showwarning('Hiba', 'Valassz tantargyat es temat!')
            return
        if disp_topic not in self.topic_map:
            messagebox.showwarning('Hiba', 'Ismeretlen temat valasztottal.')
            return
        subject, topic = self.topic_map[disp_topic]
        try:
            num = int(self.num_spin.get())
        except Exception:
            num = None
        try:
            self.time_limit = int(self.time_spin.get())
        except Exception:
            self.time_limit = 30

        qlist = self.questions.get(subject, {}).get(topic, [])
        if not qlist:
            messagebox.showwarning('Hiba', 'Nincs kerdes a temahoz.')
            return
        self.current_questions = qlist[:]
        random.shuffle(self.current_questions)
        if num and num < len(self.current_questions):
            self.current_questions = self.current_questions[:num]
        self.subject = subject
        self.topic = topic
        self.q_index = 0
        self.score = 0
        self.details = []
        self.start_time = time.time()
        self.show_question()

   
    def show_question(self):
        self.clear_main()
        if self.q_index >= len(self.current_questions):
            self.finish_quiz()
            return
        q, opts, ans = self.current_questions[self.q_index]
        self.correct_answer = ans

        hdr = ttk.Label(self.main_panel, text=f'Kerdes {self.q_index+1} / {len(self.current_questions)}', style='Header.TLabel')
        hdr.pack(pady=8)

        card = ttk.Frame(self.main_panel, style='Card.TFrame', padding=15)
        card.pack(fill='both', expand=True, padx=10, pady=10)
        ttk.Label(card, text=q, wraplength=800).pack(pady=10)

        self.answer_var = tk.IntVar(value=0)
        for i, opt in enumerate(opts, 1):
            rb = ttk.Radiobutton(card, text=opt, variable=self.answer_var, value=i)
            rb.pack(anchor='w', pady=4)

        bottom = ttk.Frame(self.main_panel)
        bottom.pack(fill='x', pady=8)
        self.time_progress = ttk.Progressbar(bottom, maximum=self.time_limit, mode='determinate')
        self.time_progress.pack(fill='x', padx=10)

        nav = ttk.Frame(self.main_panel)
        nav.pack(pady=10)
        ttk.Button(nav, text='Bead', command=self.submit_answer).pack(side='left', padx=6)
        ttk.Button(nav, text='Atugras', command=self.skip_question).pack(side='left', padx=6)

        self.q_start = time.time()
        self.time_elapsed = 0
        self.update_timer()

    def update_timer(self):
        self.time_elapsed = time.time() - self.q_start
        rem = self.time_limit - self.time_elapsed
        if rem <= 0:
            self.time_progress['value'] = self.time_limit
            self.auto_timeout()
            return
        else:
            val = min(self.time_elapsed, self.time_limit)
            self.time_progress['value'] = val
            self.timer_job = self.after(200, self.update_timer)

    def submit_answer(self):
        if self.timer_job:
            try:
                self.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None
        sel = self.answer_var.get()
        q, opts, ans = self.current_questions[self.q_index]
        correct = (sel == ans)
        if correct:
            self.score += 1
        elapsed = round(time.time() - self.q_start, 2)
        self.details.append([
            datetime.datetime.now().isoformat(), self.username, self.subject, self.topic,
            q, opts[sel-1] if 1 <= sel <= len(opts) else '', opts[ans-1], correct, elapsed
        ])
        self.q_index += 1
        self.fade_to(self.show_question)

    def skip_question(self):
        if self.timer_job:
            try:
                self.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None
        q, opts, ans = self.current_questions[self.q_index]
        elapsed = round(time.time() - self.q_start, 2)
        self.details.append([
            datetime.datetime.now().isoformat(), self.username, self.subject, self.topic,
            q, '', opts[ans-1], False, elapsed
        ])
        self.q_index += 1
        self.fade_to(self.show_question)

    def auto_timeout(self):
        q, opts, ans = self.current_questions[self.q_index]
        elapsed = round(time.time() - self.q_start, 2)
        self.details.append([
            datetime.datetime.now().isoformat(), self.username, self.subject, self.topic,
            q, '', opts[ans-1], False, elapsed
        ])
        self.q_index += 1
        self.fade_to(self.show_question)

   
    def finish_quiz(self):
        total_time = round(time.time() - self.start_time, 2)
        percent = round((self.score / len(self.current_questions)) * 100)
        self.save_score(total_time)
        self.save_csv()
        self.clear_main()
        ttk.Label(self.main_panel, text='Teszt vege', style='Header.TLabel').pack(pady=20)
        ttk.Label(self.main_panel, text=f'Eredmeny: {self.score} / {len(self.current_questions)} ({percent}%)').pack(pady=6)
        ttk.Label(self.main_panel, text=f'Ido: {total_time} mp').pack(pady=6)
        ttk.Button(self.main_panel, text='Vissza a fomenuhoz', command=lambda: self.show_home()).pack(pady=12)

    def save_score(self, total_time):
        data = load_scores()
        data.append({
            'user': self.username,
            'subject': self.subject,
            'topic': self.topic,
            'score': self.score,
            'total': len(self.current_questions),
            'time': total_time,
            'timestamp': datetime.datetime.now().isoformat()
        })
        with open(SCORES_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def save_csv(self):
        exists = os.path.exists(CSV_FILE)
        try:
            with open(CSV_FILE, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not exists:
                    writer.writerow(['timestamp','user','subject','topic','question','user_answer','correct_answer','correct','elapsed_seconds'])
                writer.writerows(self.details)
        except Exception:
            pass

    
    def show_results(self):
        self.fade_to(lambda: self._show_results())

    def _show_results(self):
        self.clear_main()
        ttk.Label(self.main_panel, text='Korabbi eredmenyek', style='Header.TLabel').pack(pady=10)
        text = tk.Text(self.main_panel, height=20, bg='#2d2d2d', fg='white')
        text.pack(fill='both', expand=True, padx=10, pady=8)
        data = load_scores()
        if not data:
            text.insert('end', 'Nincsenek eredmenyek.')
        else:
            for e in data:
                text.insert('end', f"{e.get('timestamp','?')} - {e.get('user','?')} - {e.get('score','?')}/{e.get('total','?')}")
        ttk.Button(self.main_panel, text='Vissza', command=lambda: self.show_home()).pack(pady=10)



if __name__ == '__main__':
    app = QuizApp()
    app.mainloop()
