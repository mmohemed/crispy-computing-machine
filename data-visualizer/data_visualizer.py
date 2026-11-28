# -*- coding: utf-8 -*-
"""
محلل وعارض البيانات  (Data Visualizer & Analyzer)
=================================================
مشروع مقرر: تحليل وعرض البيانات

برنامج سطح مكتب بلغة Python ومكتبة Tkinter، بواجهة عربية، يقوم بما يلي:
  1. رفع ملف بيانات (CSV أساساً، ويدعم أيضاً Excel و JSON) والتعرّف على نوعه من الامتداد.
  2. عرض البيانات في جدول، وعرض تفاصيل الملف (عدد الصفوف والأعمدة، الأنواع، القيم الناقصة، الإحصاءات).
  3. اختيار المحور X والمحور Y وطريقة الحساب (عدد / مجموع / متوسط).
  4. اختيار نوع المخطط: أعمدة (Bar) أو دائري (Pie).
  5. رسم المخطط تفاعلياً داخل نافذة البرنامج، مع التكبير والحفظ كصورة.

المكتبات:
  - tkinter          : الواجهة الرسومية (مدمجة مع Python)
  - pandas           : قراءة الملفات وتحليل البيانات
  - matplotlib       : رسم المخططات
  - arabic-reshaper و python-bidi : إظهار النص العربي بشكل صحيح عند الحاجة
                       (مع إصدارات matplotlib القديمة، وواجهة Tkinter على غير ويندوز)

التشغيل:
  pip install pandas matplotlib arabic-reshaper python-bidi
  python data_visualizer.py
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import pandas as pd
import matplotlib
matplotlib.use("TkAgg")                       # ربط matplotlib بواجهة Tkinter
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

try:
    import arabic_reshaper                    # يصل الحروف العربية ببعضها
    from bidi.algorithm import get_display    # يرتّب النص من اليمين إلى اليسار
    HAS_ARABIC_LIBS = True
except ImportError:
    HAS_ARABIC_LIBS = False

IS_WINDOWS = sys.platform.startswith("win")

# الإصدارات الحديثة من matplotlib (3.11 فأحدث) تحتوي مكتبة libraqm وتعرض العربية صحيحة بنفسها،
# أما الإصدارات الأقدم فتحتاج تجهيز النص بـ arabic-reshaper و python-bidi.
import matplotlib.ft2font as _ft2font
MPL_NATIVE_ARABIC = hasattr(_ft2font, "__libraqm_version__")


# ---------------------------------------------------------------------------
# معالجة النص العربي
# ---------------------------------------------------------------------------
def shape_ar(text):
    """تجهيز نص عربي ليظهر صحيحاً في مكان لا يدعم العربية تلقائياً."""
    text = str(text)
    if HAS_ARABIC_LIBS and any("؀" <= ch <= "ۿ" for ch in text):
        return get_display(arabic_reshaper.reshape(text))
    return text


def ui(text):
    """نص الواجهة (Tkinter): ويندوز يعرض العربية صحيحة بنفسه، وبقية الأنظمة تحتاج تجهيزاً."""
    return str(text) if IS_WINDOWS else shape_ar(text)


def plot_text(text):
    """نص المخططات (matplotlib): يُجهَّز فقط إذا كان إصدار matplotlib لا يدعم العربية بنفسه."""
    return str(text) if MPL_NATIVE_ARABIC else shape_ar(text)


# ---------------------------------------------------------------------------
# ثوابت عامة
# ---------------------------------------------------------------------------
APP_TITLE = "محلل وعارض البيانات"
COUNT_OPTION = "عدد السجلات"                 # خيار خاص في المحور Y: عدّ السجلات
AGG_OPTIONS = {"المجموع": "sum", "المتوسط": "mean"}
CHART_TYPES = {"أعمدة (Bar)": "Bar", "دائري (Pie)": "Pie"}
MAX_TABLE_ROWS = 2000                         # أقصى عدد صفوف يُعرض في الجدول
UI_FONT = "Segoe UI" if IS_WINDOWS else "DejaVu Sans"
COLORS = ["#1f6f8b", "#e0a43a", "#6b8f4e", "#c96a4a", "#8e6bb0",
          "#4fa3a5", "#d4b44a", "#9bb7c4", "#b5523b", "#7d7d7d", "#5b8cc4", "#a2c37a"]

# خطوط تدعم العربية في المخططات (يُستخدم أول خط متوفر على الجهاز)
from matplotlib import font_manager
_available_fonts = {f.name for f in font_manager.fontManager.ttflist}
matplotlib.rcParams["font.family"] = [f for f in ("Tahoma", "Segoe UI", "Arial", "DejaVu Sans")
                                      if f in _available_fonts] or ["DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False

# ترجمة أسماء أعمدة ملف المبيعات (Supermarket Sales) وقيمها إلى العربية.
# البرنامج يعمل مع أي ملف آخر؛ الأعمدة والقيم غير الموجودة هنا تظهر باسمها الأصلي.
COLUMN_AR = {
    "Invoice ID": "رقم الفاتورة", "Branch": "الفرع", "City": "المدينة",
    "Customer type": "نوع العميل", "Gender": "الجنس", "Product line": "خط المنتجات",
    "Unit price": "سعر الوحدة", "Quantity": "الكمية", "Tax 5%": "الضريبة 5%",
    "Total": "إجمالي الفاتورة", "Date": "التاريخ", "Time": "الوقت", "Payment": "طريقة الدفع",
    "cogs": "تكلفة البضاعة", "gross margin percentage": "نسبة هامش الربح",
    "gross income": "الربح الإجمالي", "Rating": "تقييم العميل",
}
VALUE_AR = {
    "Ewallet": "محفظة إلكترونية", "Cash": "نقدي", "Credit card": "بطاقة ائتمان",
    "Male": "ذكر", "Female": "أنثى", "Member": "عضو", "Normal": "عادي",
    "Yangon": "يانغون", "Mandalay": "ماندالاي", "Naypyitaw": "نايبيداو",
    "Health and beauty": "الصحة والجمال", "Electronic accessories": "الإلكترونيات",
    "Home and lifestyle": "المنزل ونمط الحياة", "Sports and travel": "الرياضة والسفر",
    "Food and beverages": "الأغذية والمشروبات", "Fashion accessories": "الأزياء والإكسسوارات",
    "Other": "أخرى",
}


def col_name(col):
    """الاسم العربي للعمود إن وُجد."""
    return COLUMN_AR.get(col, col)


def val_name(value, col=None):
    """الاسم العربي للقيمة إن وُجد (A وB وC تصبح «الفرع A» فقط في عمود الفرع)."""
    value = str(value)
    if col == "Branch" and value in ("A", "B", "C"):
        return f"الفرع {value}"
    return VALUE_AR.get(value, value)


# ---------------------------------------------------------------------------
# دوال التحليل (منفصلة عن الواجهة حتى يسهل شرحها واختبارها)
# ---------------------------------------------------------------------------
def read_data_file(path):
    """يقرأ ملف البيانات حسب امتداده ويعيده كـ DataFrame."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        # utf-8-sig يتعامل مع الملفات التي تبدأ بعلامة BOM (مثل ملفات Excel و Google Sheets)
        try:
            return pd.read_csv(path, encoding="utf-8-sig")
        except UnicodeDecodeError:
            return pd.read_csv(path, encoding="latin-1")
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(path)            # يحتاج مكتبة openpyxl لملفات xlsx
    if ext == ".json":
        return pd.read_json(path)
    raise ValueError(f"نوع الملف '{ext}' غير مدعوم. اختر ملف CSV أو Excel أو JSON.")


def prepare_chart_data(df, x_col, y_col, agg, top_n, chart_type):
    """
    يجهّز البيانات التي سترسم:
      - إذا كان Y = عدد السجلات : يحسب عدد مرات تكرار كل قيمة في عمود X.
      - إذا كان Y عموداً رقمياً : يجمّع (groupby) حسب X ويحسب المجموع أو المتوسط.
    ثم يرتّب النتائج تنازلياً ويأخذ أعلى top_n قيمة.
    في المخطط الدائري تُجمع بقية القيم في شريحة "أخرى" (فقط مع العدّ والمجموع).
    يعيد: (Series النتائج، وصف طريقة الحساب)
    """
    if y_col == COUNT_OPTION:
        series = df[x_col].astype(str).value_counts()
        measure = "عدد السجلات"
        agg = "count"
    else:
        series = df.groupby(df[x_col].astype(str))[y_col].agg(agg)
        measure = f"{'مجموع' if agg == 'sum' else 'متوسط'} {col_name(y_col)}"

    series = series.sort_values(ascending=False)

    if len(series) > top_n:
        top = series.iloc[:top_n]
        if chart_type == "Pie" and agg in ("count", "sum"):
            top = pd.concat([top, pd.Series({"Other": series.iloc[top_n:].sum()})])
        series = top
    return series, measure


def make_title(x_col, y_col, agg):
    """العنوان التلقائي للمخطط."""
    if y_col == COUNT_OPTION:
        return f"عدد السجلات حسب {col_name(x_col)}"
    word = "مجموع" if agg == "sum" else "متوسط"
    return f"{word} {col_name(y_col)} حسب {col_name(x_col)}"


def format_number(value):
    """تنسيق الأرقام: عدد صحيح بفواصل الآلاف، أو رقمان عشريان."""
    if float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:,.2f}"


# ---------------------------------------------------------------------------
# الواجهة الرسومية
# ---------------------------------------------------------------------------
class DataVisualizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(ui(APP_TITLE))
        self.root.geometry("1280x780")
        self.root.minsize(1080, 660)

        self.df = None                       # البيانات المحمّلة
        self.col_lookup = {}                 # الاسم الظاهر في القائمة ← الاسم الأصلي للعمود
        self.file_path = tk.StringVar()
        self.chart_type = tk.StringVar(value="Bar")
        self.x_display = tk.StringVar()
        self.y_display = tk.StringVar()
        self.agg = tk.StringVar(value=ui("المجموع"))
        self.top_n = tk.IntVar(value=10)
        self.title_var = tk.StringVar()
        self.status = tk.StringVar(value=ui("اختر ملف بيانات للبدء (CSV أو Excel أو JSON)."))
        self.title_edited = False            # هل عدّل المستخدم العنوان يدوياً؟

        self._build_style()
        self._build_layout()

    # ---------------- أسماء الأعمدة في القوائم ----------------
    def _display(self, col):
        """الاسم الظاهر للعمود في القوائم: العربي ثم الأصلي بين قوسين."""
        if col == COUNT_OPTION:
            return ui(COUNT_OPTION)
        ar = COLUMN_AR.get(col)
        return ui(f"{ar} ({col})") if ar else str(col)

    @property
    def x_col(self):
        return self.col_lookup.get(self.x_display.get(), "")

    @property
    def y_col(self):
        return self.col_lookup.get(self.y_display.get(), COUNT_OPTION)

    def _agg_code(self):
        for name, code in AGG_OPTIONS.items():
            if ui(name) == self.agg.get():
                return code
        return "sum"

    # ---------------- بناء الواجهة ----------------
    def _build_style(self):
        style = ttk.Style()
        if "clam" in style.theme_names() and not IS_WINDOWS:
            style.theme_use("clam")
        style.configure(".", font=(UI_FONT, 10))
        style.configure("Header.TLabel", font=(UI_FONT, 16, "bold"), foreground="#1f6f8b")
        style.configure("Section.TLabelframe.Label", font=(UI_FONT, 11, "bold"), foreground="#1d2b33")
        style.configure("Accent.TButton", font=(UI_FONT, 11, "bold"))
        style.configure("Treeview.Heading", font=(UI_FONT, 9, "bold"))
        style.configure("TNotebook.Tab", font=(UI_FONT, 10, "bold"), padding=(14, 4))

    def _build_layout(self):
        # العنوان الرئيسي (من اليمين)
        header = ttk.Frame(self.root, padding=(12, 8))
        header.pack(fill="x")
        ttk.Label(header, text=ui(APP_TITLE), style="Header.TLabel").pack(side="right")
        ttk.Label(header, text=ui("ارفع ملف البيانات، واختر المحاور ونوع المخطط، ثم اضغط «ارسم المخطط»."),
                  foreground="#555").pack(side="right", padx=14)

        body = ttk.Frame(self.root, padding=(10, 0, 10, 6))
        body.pack(fill="both", expand=True)

        # اللوحة اليمنى: أدوات التحكم (الواجهة من اليمين إلى اليسار)
        controls = ttk.Frame(body, width=350)
        controls.pack(side="right", fill="y", padx=(10, 0))
        controls.pack_propagate(False)
        self._build_file_section(controls)
        self._build_chart_section(controls)

        # اللوحة اليسرى: تبويبان (المخطط - جدول البيانات)
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(side="right", fill="both", expand=True)
        self.chart_tab = ttk.Frame(self.tabs)
        self.table_tab = ttk.Frame(self.tabs)
        self.tabs.add(self.chart_tab, text=ui("المخطط"))
        self.tabs.add(self.table_tab, text=ui("جدول البيانات"))
        self._build_table(self.table_tab)
        self._build_chart_area(self.chart_tab)

        # شريط الحالة
        ttk.Label(self.root, textvariable=self.status, relief="sunken", anchor="e",
                  padding=(8, 3)).pack(fill="x", side="bottom")

    def _row_label(self, parent, text, row, pady=(8, 0)):
        ttk.Label(parent, text=ui(text), anchor="e").grid(row=row, column=1, sticky="e", pady=pady)

    def _build_file_section(self, parent):
        box = ttk.LabelFrame(parent, text=ui(" ١. ملف البيانات "), style="Section.TLabelframe",
                             padding=10, labelanchor="ne")
        box.pack(fill="x", pady=(0, 10))
        ttk.Label(box, text=ui("الملف:")).grid(row=0, column=2, sticky="e")
        ttk.Entry(box, textvariable=self.file_path, width=24).grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(box, text=ui("استعراض..."), command=self.browse_file).grid(row=0, column=0)
        ttk.Button(box, text=ui("عرض البيانات"), command=self.show_data).grid(
            row=1, column=1, columnspan=2, sticky="ew", pady=(8, 0), padx=(4, 0))
        ttk.Button(box, text=ui("تفاصيل الملف"), command=self.show_info).grid(
            row=1, column=0, sticky="ew", pady=(8, 0))
        box.columnconfigure(1, weight=1)

    def _build_chart_section(self, parent):
        box = ttk.LabelFrame(parent, text=ui(" ٢. إعدادات المخطط "), style="Section.TLabelframe",
                             padding=10, labelanchor="ne")
        box.pack(fill="x")

        self._row_label(box, "نوع المخطط:", 0, pady=2)
        types = ttk.Frame(box)
        types.grid(row=0, column=0, sticky="e", pady=2)
        for name, code in reversed(list(CHART_TYPES.items())):
            ttk.Radiobutton(types, text=ui(name), value=code, variable=self.chart_type).pack(side="left", padx=4)

        self._row_label(box, "المحور X (الفئات):", 1)
        self.x_combo = ttk.Combobox(box, textvariable=self.x_display, state="readonly", justify="right")
        self.x_combo.grid(row=2, column=0, columnspan=2, sticky="ew")

        self._row_label(box, "المحور Y (القيمة):", 3)
        self.y_combo = ttk.Combobox(box, textvariable=self.y_display, state="readonly", justify="right")
        self.y_combo.grid(row=4, column=0, columnspan=2, sticky="ew")

        self._row_label(box, "طريقة الحساب:", 5)
        self.agg_combo = ttk.Combobox(box, textvariable=self.agg, state="disabled", justify="right",
                                      values=[ui(a) for a in AGG_OPTIONS], width=14)
        self.agg_combo.grid(row=5, column=0, sticky="e", pady=(8, 0))

        self._row_label(box, "عدد الفئات المعروضة:", 6)
        ttk.Spinbox(box, from_=2, to=50, textvariable=self.top_n, width=6, justify="center").grid(
            row=6, column=0, sticky="e", pady=(8, 0))

        self._row_label(box, "عنوان المخطط:", 7)
        title_entry = ttk.Entry(box, textvariable=self.title_var, justify="right")
        title_entry.grid(row=8, column=0, columnspan=2, sticky="ew")
        title_entry.bind("<Key>", lambda e: setattr(self, "title_edited", True))

        ttk.Button(box, text=ui("ارسم المخطط"), style="Accent.TButton", command=self.visualize).grid(
            row=9, column=0, columnspan=2, sticky="ew", pady=(14, 4), ipady=4)
        ttk.Button(box, text=ui("حفظ المخطط كصورة"), command=self.save_chart).grid(
            row=10, column=0, columnspan=2, sticky="ew")
        box.columnconfigure(0, weight=1)

        # تحديث الواجهة عند تغيير الاختيارات
        self.x_combo.bind("<<ComboboxSelected>>", lambda e: self._update_title())
        self.y_combo.bind("<<ComboboxSelected>>", lambda e: self._on_y_change())
        self.agg_combo.bind("<<ComboboxSelected>>", lambda e: self._update_title())

        tips = ["إرشادات:",
                "• المحور X: عمود نصي (مثل خط المنتجات أو الفرع).",
                "• المحور Y: عدد السجلات، أو عمود رقمي (مثل الإجمالي).",
                "• المخطط الدائري يناسب الفئات القليلة."]
        for i, t in enumerate(tips):
            ttk.Label(parent, text=ui(t), foreground="#555", anchor="e").pack(fill="x", pady=(10 if i == 0 else 0, 0))

    def _build_table(self, parent):
        self.table_info = ttk.Label(parent, text=ui("لم يتم تحميل بيانات بعد."), foreground="#555",
                                    padding=(4, 4), anchor="e")
        self.table_info.pack(fill="x")
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, show="headings")
        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=1, sticky="nsew")
        vsb.grid(row=0, column=0, sticky="ns")
        hsb.grid(row=1, column=1, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

    def _build_chart_area(self, parent):
        self.figure = Figure(figsize=(8, 5.5), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=parent)
        toolbar = NavigationToolbar2Tk(self.canvas, parent, pack_toolbar=False)   # أدوات التكبير والتحريك والحفظ
        toolbar.update()
        toolbar.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self._draw_placeholder("حمّل ملف البيانات ثم اضغط «ارسم المخطط»")

    # ---------------- ١. رفع الملف وعرضه ----------------
    def browse_file(self):
        path = filedialog.askopenfilename(
            title=ui("اختر ملف البيانات"),
            filetypes=[("Data files", "*.csv *.xlsx *.xls *.json"), ("CSV files", "*.csv"),
                       ("Excel files", "*.xlsx *.xls"), ("JSON files", "*.json"), ("All files", "*.*")])
        if path:
            self.load_file(path)

    def load_file(self, path):
        """يقرأ الملف ويحدّث القوائم والجدول. يعيد True عند النجاح."""
        try:
            df = read_data_file(path)
        except ImportError:
            messagebox.showerror(ui("مكتبة ناقصة"),
                                 ui("قراءة ملفات Excel تحتاج مكتبة openpyxl.\n\nنفّذ الأمر:  pip install openpyxl"))
            return False
        except Exception as err:
            messagebox.showerror(ui("تعذّرت قراءة الملف"), ui(str(err)))
            return False
        if df.empty:
            messagebox.showwarning(ui("ملف فارغ"), ui("الملف المختار لا يحتوي على بيانات."))
            return False

        self.df = df
        self.file_path.set(path)
        self._fill_column_lists()
        self.show_data()
        ext = os.path.splitext(path)[1].upper().lstrip(".")
        self.status.set(ui(f"تم تحميل ملف {ext} «{os.path.basename(path)}»: "
                           f"{len(df):,} صف × {len(df.columns)} عمود."))
        return True

    def _fill_column_lists(self):
        cols = list(self.df.columns)
        numeric = [c for c in cols if pd.api.types.is_numeric_dtype(self.df[c])]
        text_cols = [c for c in cols if c not in numeric]
        # الاسم الظاهر ← الاسم الأصلي (نعرض العربي ونحلل بالاسم الأصلي)
        self.col_lookup = {self._display(c): c for c in cols}
        self.col_lookup[self._display(COUNT_OPTION)] = COUNT_OPTION
        # الأعمدة النصية أولاً في قائمة X لأنها الأنسب للفئات، والأعمدة الرقمية فقط في Y
        self.x_combo["values"] = [self._display(c) for c in text_cols + numeric]
        self.y_combo["values"] = [self._display(COUNT_OPTION)] + [self._display(c) for c in numeric]
        default_x = next((c for c in text_cols if 1 < self.df[c].nunique() <= 12), cols[0])
        self.x_display.set(self._display(default_x))
        self.y_display.set(self._display(COUNT_OPTION))
        self.title_edited = False
        self._on_y_change()

    def show_data(self):
        if not self._require_data():
            return
        df = self.df
        cols = list(df.columns)
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = cols
        self.tree["displaycolumns"] = cols[::-1]          # أول عمود يظهر على اليمين
        text_cols = {c for c in cols if not pd.api.types.is_numeric_dtype(df[c])}
        sample = df.head(100)
        for col in cols:
            header = col_name(col)
            longest = max([len(header)] + [len(val_name(v, col)) for v in sample[col].astype(str)])
            self.tree.heading(col, text=ui(header))
            self.tree.column(col, width=max(70, min(240, longest * 8 + 16)), stretch=False,
                             anchor="e" if col in text_cols else "center")
        for row in df.head(MAX_TABLE_ROWS).itertuples(index=False):
            values = []
            for col, v in zip(cols, row):
                if pd.isna(v):
                    values.append("")
                elif col in text_cols:
                    values.append(ui(val_name(v, col)))
                else:
                    values.append(v)
            self.tree.insert("", "end", values=values)
        shown = min(len(df), MAX_TABLE_ROWS)
        self.table_info.config(text=ui(f"عرض {shown:,} من {len(df):,} صف  •  {len(cols)} عمود"))
        self.tabs.select(self.table_tab)

    def show_info(self):
        """نافذة تفاصيل الملف: الشكل، والأعمدة وأنواعها، والقيم الناقصة، والإحصاءات الوصفية."""
        if not self._require_data():
            return
        df = self.df
        win = tk.Toplevel(self.root)
        win.title(ui("تفاصيل الملف"))
        win.geometry("900x640")

        summary = ttk.Frame(win, padding=10)
        summary.pack(fill="x")
        n_num = sum(pd.api.types.is_numeric_dtype(df[c]) for c in df.columns)
        facts = [("اسم الملف", os.path.basename(self.file_path.get())),
                 ("عدد الصفوف (السجلات)", f"{df.shape[0]:,}"),
                 ("عدد الأعمدة", f"{df.shape[1]}  ({n_num} رقمي، {df.shape[1] - n_num} نصي)"),
                 ("القيم الناقصة", f"{int(df.isna().sum().sum()):,}"),
                 ("الصفوف المكررة", f"{int(df.duplicated().sum()):,}")]
        for i, (k, v) in enumerate(facts):
            ttk.Label(summary, text=ui(k + ":"), font=(UI_FONT, 10, "bold")).grid(row=i, column=1, sticky="e", padx=6)
            ttk.Label(summary, text=ui(v)).grid(row=i, column=0, sticky="e")
        summary.columnconfigure(0, weight=1)

        def make_table(title, headers, rows):
            ttk.Label(win, text=ui(title), font=(UI_FONT, 11, "bold"), foreground="#1f6f8b",
                      anchor="e").pack(fill="x", padx=10, pady=(8, 2))
            frame = ttk.Frame(win)
            frame.pack(fill="both", expand=True, padx=10, pady=(0, 6))
            ids = [str(i) for i in range(len(headers))]
            tv = ttk.Treeview(frame, columns=ids, show="headings", height=min(len(rows), 9))
            tv["displaycolumns"] = ids[::-1]
            for i, h in zip(ids, headers):
                tv.heading(i, text=ui(h))
                tv.column(i, width=170 if i == "0" else 105, anchor="e" if i == "0" else "center")
            for r in rows:
                tv.insert("", "end", values=[ui(x) for x in r])
            sb = ttk.Scrollbar(frame, orient="vertical", command=tv.yview)
            tv.configure(yscrollcommand=sb.set)
            tv.pack(side="right", fill="both", expand=True)
            sb.pack(side="left", fill="y")

        kind = lambda c: "رقمي" if pd.api.types.is_numeric_dtype(df[c]) else "نصي"
        make_table("الأعمدة", ["العمود", "النوع", "القيم الموجودة", "القيم الناقصة", "القيم المختلفة"],
                   [[col_name(c), kind(c), int(df[c].notna().sum()), int(df[c].isna().sum()), int(df[c].nunique())]
                    for c in df.columns])
        numeric = df.select_dtypes("number")
        if not numeric.empty:
            d = numeric.describe().T
            make_table("الإحصاءات الوصفية للأعمدة الرقمية",
                       ["العمود", "المتوسط", "الانحراف المعياري", "أقل قيمة", "الوسيط", "أعلى قيمة"],
                       [[col_name(c), f"{r['mean']:.2f}", f"{r['std']:.2f}", f"{r['min']:.2f}",
                         f"{r['50%']:.2f}", f"{r['max']:.2f}"] for c, r in d.iterrows()])

    # ---------------- ٢. إعدادات المخطط ----------------
    def _on_y_change(self):
        # طريقة الحساب (مجموع/متوسط) تُفعّل فقط عند اختيار عمود رقمي في Y
        self.agg_combo.config(state="disabled" if self.y_col == COUNT_OPTION else "readonly")
        self._update_title()

    def _update_title(self):
        """اقتراح عنوان تلقائي للمخطط ما لم يكتب المستخدم عنواناً بنفسه."""
        if self.title_edited or not self.x_col:
            return
        self.title_var.set(ui(make_title(self.x_col, self.y_col, self._agg_code())))

    def _chart_title(self):
        """العنوان الذي يُكتب على المخطط."""
        if self.title_edited and self.title_var.get().strip():
            return self.title_var.get().strip()
        return make_title(self.x_col, self.y_col, self._agg_code())

    # ---------------- ٣. الرسم ----------------
    def visualize(self):
        if not self._require_data():
            return
        x, y, chart = self.x_col, self.y_col, self.chart_type.get()
        if not x:
            messagebox.showwarning(ui("المحور X"), ui("اختر عموداً للمحور X."))
            return
        if x == y:
            messagebox.showwarning(ui("نفس العمود"), ui("يجب أن يكون المحور X مختلفاً عن المحور Y."))
            return
        try:
            top_n = int(self.top_n.get())
        except (tk.TclError, ValueError):
            top_n = 10
        top_n = max(2, min(top_n, 50))
        agg = self._agg_code()

        data, measure = prepare_chart_data(self.df, x, y, agg, top_n, chart)
        if data.empty:
            messagebox.showwarning(ui("لا توجد بيانات"), ui("لا توجد بيانات لرسمها بهذه الاختيارات."))
            return
        if chart == "Pie" and (data < 0).any():
            messagebox.showwarning(ui("المخطط الدائري"), ui("المخطط الدائري لا يعرض القيم السالبة، استخدم مخطط الأعمدة."))
            return

        labels = [val_name(i, x) for i in data.index]
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        if chart == "Bar":
            # النسبة تُحسب من إجمالي كل البيانات، وليس من الفئات المعروضة فقط
            grand_total = len(self.df) if y == COUNT_OPTION else self.df[y].sum()
            self._draw_bar(ax, labels, data.values, col_name(x), measure,
                           show_percent=(agg in ("count", "sum")), total=grand_total)
        else:
            self._draw_pie(ax, labels, data.values)
        ax.set_title(plot_text(self._chart_title()), fontsize=15, fontweight="bold", color="#1d2b33", pad=14)
        self.figure.tight_layout()
        self.canvas.draw()
        self.tabs.select(self.chart_tab)

        total_cats = self.df[x].nunique()
        note = f" (أعلى {top_n} من {total_cats} فئة)" if total_cats > top_n else ""
        kind = "أعمدة" if chart == "Bar" else "دائري"
        self.status.set(ui(f"مخطط {kind}: {measure} حسب {col_name(x)}{note}."))

    def _draw_bar(self, ax, labels, values, x_label, y_label, show_percent, total):
        bars = ax.bar([plot_text(l) for l in labels], values, color=COLORS[0], edgecolor="white")
        bars[0].set_color(COLORS[1])                        # تمييز أعلى قيمة بلون مختلف
        for bar, value in zip(bars, values):
            text = format_number(value)
            if show_percent and total:
                text += f"\n({value / total * 100:.1f}%)"
            ax.annotate(text, (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                        ha="center", va="bottom", fontsize=9, xytext=(0, 3), textcoords="offset points")
        ax.set_xlabel(plot_text(x_label), fontsize=12)
        ax.set_ylabel(plot_text(y_label), fontsize=12)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)
        ax.set_axisbelow(True)
        ax.margins(y=0.18)
        if len(labels) > 4 or max(len(l) for l in labels) > 12:
            ax.tick_params(axis="x", rotation=30)
            for lbl in ax.get_xticklabels():
                lbl.set_horizontalalignment("right")

    def _draw_pie(self, ax, labels, values):
        colors = [COLORS[i % len(COLORS)] for i in range(len(values))]
        wedges, _, autotexts = ax.pie(
            values, labels=None, colors=colors, startangle=90, counterclock=False,
            autopct=lambda p: f"{p:.1f}%" if p >= 3 else "", pctdistance=0.75,
            wedgeprops={"edgecolor": "white", "linewidth": 1.5})
        for t in autotexts:
            t.set_color("white")
            t.set_fontweight("bold")
        legend_labels = [plot_text(f"{lab} ({format_number(v)})") for lab, v in zip(labels, values)]
        ax.legend(wedges, legend_labels, loc="center left", bbox_to_anchor=(1, 0.5), frameon=False, fontsize=11)
        ax.axis("equal")

    def _draw_placeholder(self, message):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.text(0.5, 0.5, plot_text(message), ha="center", va="center", fontsize=14, color="#777")
        ax.axis("off")
        self.canvas.draw()

    def save_chart(self):
        if self.df is None:
            messagebox.showinfo(ui("لا يوجد مخطط"), ui("ارسم المخطط أولاً."))
            return
        path = filedialog.asksaveasfilename(
            title=ui("حفظ المخطط"), defaultextension=".png",
            filetypes=[("PNG image", "*.png"), ("JPEG image", "*.jpg"), ("PDF file", "*.pdf")])
        if path:
            self.figure.savefig(path, dpi=150, bbox_inches="tight")
            self.status.set(ui(f"تم حفظ المخطط في: {path}"))

    # ---------------- أدوات مساعدة ----------------
    def _require_data(self):
        if self.df is None:
            messagebox.showinfo(ui("لا توجد بيانات"), ui("اختر ملف البيانات أولاً (زر «استعراض...»)."))
            return False
        return True


def main():
    if not HAS_ARABIC_LIBS and not (IS_WINDOWS and MPL_NATIVE_ARABIC):
        print("تنبيه: لعرض العربية في المخططات بشكل صحيح ثبّت:  pip install arabic-reshaper python-bidi")
    root = tk.Tk()
    DataVisualizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
