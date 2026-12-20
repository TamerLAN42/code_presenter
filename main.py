import ast
import csv
import json
import os
import pickle
import tkinter as tk
from tkinter import messagebox, ttk

TITLE = "Презентатор обследований МСЭ"
CSV_PATH = "mse_valid.csv"
CACHE_PATH = "mse_valid.cache.pkl"

# Таблица перевода русской раскладки в английскую (для str.translate)
_TRANSLIT_TABLE = str.maketrans({
    'а': 'f', 'б': ',', 'в': 'd', 'г': 'u', 'д': 'l',
    'е': 't', 'ё': '`', 'ж': ';', 'з': 'p', 'и': 'b',
    'й': 'q', 'к': 'r', 'л': 'k', 'м': 'v', 'н': 'y',
    'о': 'j', 'п': 'g', 'р': 'h', 'с': 'c', 'т': 'n',
    'у': 'e', 'ф': 'a', 'х': '[', 'ц': 'w', 'ч': 'x',
    'ш': 'i', 'щ': 'o', 'ъ': ']', 'ы': 's', 'ь': 'm',
    'э': "'", 'ю': '.', 'я': 'z',
    'А': 'F', 'Б': ',', 'В': 'D', 'Г': 'U', 'Д': 'L',
    'Е': 'T', 'Ё': '`', 'Ж': ';', 'З': 'P', 'И': 'B',
    'Й': 'Q', 'К': 'R', 'Л': 'K', 'М': 'V', 'Н': 'Y',
    'О': 'J', 'П': 'G', 'Р': 'H', 'С': 'C', 'Т': 'N',
    'У': 'E', 'Ф': 'A', 'Х': '[', 'Ц': 'W', 'Ч': 'X',
    'Ш': 'I', 'Щ': 'O', 'Ъ': ']', 'Ы': 'S', 'Ь': 'M',
    'Э': "'", 'Ю': '.', 'Я': 'Z',
})


def transliterate(text: str) -> str:
    """Переводит русскую раскладку в английскую."""
    return text.translate(_TRANSLIT_TABLE)


def _parse_exams(raw: str):
    """Парсит список обследований из строки CSV (JSON или Python-literal)."""
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return ast.literal_eval(raw)


def load_index(csv_path: str = CSV_PATH, cache_path: str = CACHE_PATH) -> dict:
    """Строит (или загружает из кэша) индекс: код МКБ -> множество обследований."""
    # Пробуем загрузить кэш, если он свежее CSV
    if os.path.exists(cache_path) and os.path.exists(csv_path):
        if os.path.getmtime(cache_path) >= os.path.getmtime(csv_path):
            try:
                with open(cache_path, "rb") as f:
                    return pickle.load(f)
            except Exception:
                pass  # кэш битый — перестроим

    index: dict[str, set[str]] = {}
    with open(csv_path, mode="r", newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            mkb = row["mkb"]
            exams = _parse_exams(row["code"])
            index.setdefault(mkb, set()).update(exams)

    # Сохраняем кэш (не критично, если не получится)
    try:
        with open(cache_path, "wb") as f:
            pickle.dump(index, f, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception:
        pass

    return index


class App:
    def __init__(self, root: tk.Tk, index: dict):
        self.root = root
        self.index = index
        self.match_obs: set[str] = set()
        self.code_buffer: list[str] = []

        root.title(TITLE)
        root.geometry("820x760")
        root.minsize(600, 520)

        self._setup_style()
        self._build_ui()
        self.entry.focus_set()

    def _setup_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        base_font = ("Segoe UI", 10)
        style.configure(".", font=base_font)
        style.configure("TFrame", background="#f5f6f8")
        style.configure("TLabel", background="#f5f6f8")
        style.configure("Header.TLabel",
                        font=("Segoe UI", 14, "bold"),
                        background="#f5f6f8",
                        foreground="#1f2937")
        style.configure("Subheader.TLabel",
                        font=("Segoe UI", 9),
                        background="#f5f6f8",
                        foreground="#6b7280")
        style.configure("TButton", padding=(12, 6))
        style.configure("Accent.TButton",
                        padding=(14, 6),
                        font=("Segoe UI", 10, "bold"))
        style.configure("Status.TLabel",
                        background="#e9ebef",
                        foreground="#374151",
                        padding=(10, 4))
        style.configure("TLabelframe", background="#f5f6f8")
        style.configure("TLabelframe.Label",
                        background="#f5f6f8",
                        foreground="#374151",
                        font=("Segoe UI", 10, "bold"))
        self.root.configure(background="#f5f6f8")

    # ---------- UI ----------
    def _build_ui(self):
        root = self.root
        root.grid_columnconfigure(0, weight=1)
        root.grid_rowconfigure(4, weight=1)

        # Шапка
        header = ttk.Frame(root, padding=(16, 14, 16, 4))
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text=TITLE, style="Header.TLabel")\
            .pack(anchor="w")
        ttk.Label(header,
                  text="Введите код МКБ и нажмите Enter, чтобы добавить его в список",
                  style="Subheader.TLabel").pack(anchor="w", pady=(2, 0))

        # Панель ввода
        top = ttk.Frame(root, padding=(16, 10, 16, 0))
        top.grid(row=1, column=0, sticky="ew")
        top.grid_columnconfigure(1, weight=1)

        ttk.Label(top, text="Код МКБ:").grid(row=0, column=0, sticky="w")
        self.entry = ttk.Entry(top)
        self.entry.grid(row=0, column=1, sticky="ew", padx=(10, 10), ipady=3)
        self.entry.bind("<Return>", self.action_add_code)

        ttk.Button(top, text="Дополнить список",
                   style="Accent.TButton",
                   command=self.action_add_code)\
            .grid(row=0, column=2)

        # Панель кнопок
        btns = ttk.Frame(root, padding=(16, 10, 16, 0))
        btns.grid(row=2, column=0, sticky="ew")
        ttk.Button(btns, text="Вывести названия",
                   command=self.action_get_output)\
            .pack(side="left", padx=(0, 8))
        ttk.Button(btns, text="Копировать",
                   command=self.copy_to_clipboard)\
            .pack(side="left", padx=(0, 8))
        ttk.Button(btns, text="Очистить",
                   command=self.clear_output)\
            .pack(side="left")

        # Панель учтённых кодов МКБ (отдельно от результатов)
        codes_frame = ttk.LabelFrame(root, text="Учтённые коды МКБ",
                                     padding=(10, 6, 10, 8))
        codes_frame.grid(row=3, column=0, sticky="ew",
                         padx=16, pady=(10, 0))
        codes_frame.grid_columnconfigure(0, weight=1)

        self.codes_text = tk.Text(
            codes_frame,
            height=3,
            wrap="word",
            font=("Consolas", 10),
            relief="flat",
            borderwidth=0,
            padx=8, pady=6,
            background="#ffffff",
            foreground="#1f2937",
            highlightthickness=1,
            highlightbackground="#d1d5db",
            highlightcolor="#9ca3af",
        )
        self.codes_text.grid(row=0, column=0, sticky="ew")
        self.codes_text.configure(state="disabled")

        # Поле вывода со скроллбаром
        out_frame = ttk.LabelFrame(root, text="Результат",
                                   padding=(10, 8, 10, 10))
        out_frame.grid(row=4, column=0, sticky="nsew",
                       padx=16, pady=(10, 10))
        out_frame.grid_columnconfigure(0, weight=1)
        out_frame.grid_rowconfigure(0, weight=1)

        self.output_text = tk.Text(
            out_frame,
            wrap="word",
            height=20,
            font=("Consolas", 10),
            relief="flat",
            borderwidth=0,
            padx=10, pady=8,
            background="#ffffff",
            foreground="#1f2937",
            insertbackground="#1f2937",
            highlightthickness=1,
            highlightbackground="#d1d5db",
            highlightcolor="#9ca3af",
        )
        self.output_text.grid(row=0, column=0, sticky="nsew")

        scroll = ttk.Scrollbar(out_frame, orient="vertical",
                               command=self.output_text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.output_text.configure(yscrollcommand=scroll.set)

        # Статус-бар
        self.status_var = tk.StringVar(value="Готово")
        ttk.Label(root, textvariable=self.status_var, anchor="w",
                  style="Status.TLabel")\
            .grid(row=5, column=0, sticky="ew")

    def _set_status(self, text: str, revert_after: int | None = None):
        self.status_var.set(text)
        if revert_after:
            self.root.after(revert_after, lambda: self.status_var.set("Готово"))

    def display_output(self, text: str):
        self.output_text.insert(tk.END, text + "\n")
        self.output_text.see(tk.END)

    def _refresh_codes_view(self):
        """Обновляет отдельную панель с учтёнными кодами МКБ."""
        self.codes_text.configure(state="normal")
        self.codes_text.delete("1.0", tk.END)
        self.codes_text.insert("1.0", ", ".join(self.code_buffer) or "—")
        self.codes_text.configure(state="disabled")

    # ---------- Действия ----------
    def action_add_code(self, event=None):
        raw = self.entry.get().strip()
        self.entry.delete(0, tk.END)

        # Пустой ввод — показать результат
        if not raw:
            self.action_get_output()
            return "break"

        code = transliterate(raw).upper()

        if code in self.code_buffer:
            self._set_status(f"Код {code} уже добавлен", revert_after=2000)
            return "break"

        local_exams = self.index.get(code, set())

        self.display_output(f"Введённый код МКБ: {code}")
        self.display_output(f"Найдено обследований: {len(local_exams)}")

        self.match_obs.update(local_exams)
        self.code_buffer.append(code)
        self._refresh_codes_view()
        self._set_status(f"Добавлено: {code} (+{len(local_exams)})")
        return "break"

    def action_get_output(self):
        self.output_text.delete("1.0", tk.END)

        if not self.match_obs:
            self.display_output("Ничего не найдено.")
        else:
            for name in sorted(self.match_obs):
                self.display_output(name)

        self.match_obs = set()
        self.code_buffer = []
        self._refresh_codes_view()
        self.entry.delete(0, tk.END)
        self._set_status("Вывод сформирован")

    def copy_to_clipboard(self):
        text = self.output_text.get("1.0", tk.END).strip()
        if not text:
            self._set_status("Нечего копировать", revert_after=2000)
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self._set_status("Текст скопирован в буфер обмена", revert_after=2000)

    def clear_output(self):
        self.output_text.delete("1.0", tk.END)
        self.entry.delete(0, tk.END)
        self.match_obs = set()
        self.code_buffer = []
        self._refresh_codes_view()
        self._set_status("Очищено", revert_after=2000)


def main():
    root = tk.Tk()
    try:
        index = load_index()
    except Exception as e:
        messagebox.showerror(TITLE, f"Не удалось загрузить данные:\n{e}")
        root.destroy()
        return

    App(root, index)
    root.mainloop()


if __name__ == "__main__":
    main()
