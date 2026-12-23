from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
                             QFrame, QListWidget, QListWidgetItem, QTextEdit, QPushButton,
                             QSizePolicy)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QPalette
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from app.viewmodels.stats_vm import StatsViewModel
from matplotlib.ticker import MaxNLocator

class StatsLoader(QThread):
    """Фоновый загрузчик данных статистики — не блокирует UI."""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, vm, days):
        super().__init__()
        self.vm = vm
        self.days = days

    def run(self):
        try:
            data = self.vm.get_stats_data(days=self.days)
            self.finished.emit(data if data else {})
        except Exception as e:
            self.error.emit(str(e))


class StatsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.vm = StatsViewModel()
        self.data = {}
        self._loader = None

        layout = QVBoxLayout(self)

        # --- 1. Панель управления (сверху) ---
        top_layout = QHBoxLayout()

        self.combo_metric = QComboBox()
        self.combo_metric.addItems(["Задачи по колонкам", "Выполнено за период", "Затраченное время"])
        self.combo_metric.currentIndexChanged.connect(self.on_metric_changed)

        self.combo_chart = QComboBox()
        self.combo_chart.setObjectName("chart_combo")
        self.combo_chart.addItems(["Столбчатая", "Круговая"])
        self.combo_chart.currentIndexChanged.connect(self.build_chart)

        self.combo_time_target = QComboBox()
        self.combo_time_target.addItems(["Задача", "Раздел задач", "Задачи для сравнения", "Разделы для сравнения"])
        self.combo_time_target.setVisible(False)
        self.combo_time_target.currentIndexChanged.connect(self.on_time_target_changed)

        self.combo_single_select = QComboBox()
        self.combo_single_select.setObjectName("stats_combo")
        self.combo_single_select.setVisible(False)
        self.combo_single_select.currentIndexChanged.connect(self.build_chart)

        self.combo_period = QComboBox()
        self.combo_period.addItems(["За день", "За неделю", "За месяц"])
        self.combo_period.setVisible(False)
        self.combo_period.currentIndexChanged.connect(self.load_data)

        top_layout.addWidget(QLabel("<b>Показатель:</b>"))
        top_layout.addWidget(self.combo_metric)

        self.lbl_type = QLabel("<b>Тип:</b>")
        top_layout.addWidget(self.lbl_type)
        top_layout.addWidget(self.combo_chart)

        top_layout.addWidget(self.combo_time_target)
        top_layout.addWidget(self.combo_single_select)
        top_layout.addWidget(self.combo_period)
        top_layout.addStretch()
        layout.addLayout(top_layout)

        # --- 2. График и Таблица (СВЕРХУ, ПО ЦЕНТРУ) ---
        chart_layout = QHBoxLayout()
        chart_layout.addStretch(1)

        # Фиксированный figsize — НЕ меняем в build_chart!
        self.figure = Figure(figsize=(9, 5), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.canvas.setMinimumSize(480, 320)
        chart_layout.addWidget(self.canvas, stretch=4)

        # Белый куб: фиксируем размеры, чтобы не растягивался
        self.compare_text = QTextEdit()
        self.compare_text.setReadOnly(True)
        self.compare_text.setVisible(False)
        self.compare_text.setFixedWidth(250)
        self.compare_text.setMaximumWidth(250)
        self.compare_text.setMaximumHeight(400)
        self.compare_text.setMinimumHeight(100)
        self.compare_text.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        self.compare_text.setObjectName("compare_text")
        chart_layout.addWidget(self.compare_text, stretch=0)

        chart_layout.addStretch(1)
        layout.addLayout(chart_layout)

        # --- 3. Кнопка "Выбрать все" НАД списком галочек (под графиком) ---
        self.compare_container = QVBoxLayout()
        self.compare_container.setSpacing(6)
        self.compare_container.setContentsMargins(0, 0, 0, 0)

        self.btn_select_all = QPushButton("Выбрать все")
        self.btn_select_all.setObjectName("btn_select_all")
        self.btn_select_all.setVisible(False)
        self.btn_select_all.clicked.connect(self.toggle_select_all)
        self.compare_container.addWidget(self.btn_select_all, alignment=Qt.AlignmentFlag.AlignLeft)

        self.compare_list = QListWidget()
        self.compare_list.setFixedHeight(135)
        self.compare_list.setVisible(False)
        self.compare_list.itemChanged.connect(self.build_chart)
        self.compare_container.addWidget(self.compare_list)

        layout.addLayout(self.compare_container)

        # --- 4. Нижняя панель ---
        self.summary_frame = QFrame()
        self.summary_frame.setObjectName("summary_frame")
        summary_layout = QHBoxLayout(self.summary_frame)

        self.lbl_total = QLabel("Всего задач: 0")
        self.lbl_in_progress = QLabel("В работе: 0")
        self.lbl_done = QLabel("Выполнено: 0")
        self.lbl_time = QLabel("Затраченное время: -")

        for lbl in [self.lbl_total, self.lbl_in_progress, self.lbl_done, self.lbl_time]:
            lbl.setProperty("class", "summary_label")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            summary_layout.addWidget(lbl)
        layout.addWidget(self.summary_frame)

        self.is_initialized = False
        self.lbl_time.setVisible(self.combo_metric.currentText() == "Затраченное время")

    def showEvent(self, event):
        super().showEvent(event)
        if not self.is_initialized:
            self.is_initialized = True
            QTimer.singleShot(0, self._initial_load)
        else:
            self.refresh_data_only()

    def _initial_load(self):
        self.load_data()

    def load_data(self):
        period_idx = self.combo_period.currentIndex()
        days = 1 if period_idx == 0 else (7 if period_idx == 1 else 30)
        if self._loader is not None and self._loader.isRunning():
            return
        self._loader = StatsLoader(self.vm, days)
        self._loader.finished.connect(self._on_data_loaded)
        self._loader.error.connect(self._on_data_error)
        self._loader.start()

    def _on_data_loaded(self, data):
        self.data = data
        if not self.data:
            return
        self.update_summary()
        self.on_metric_changed()

    def _on_data_error(self, msg):
        print(f"Ошибка загрузки статистики: {msg}")

    def refresh_data_only(self):
        saved_metric = self.combo_metric.currentText()
        saved_time_target = self.combo_time_target.currentText()
        saved_single = self.combo_single_select.currentText()

        checked_items = []
        for i in range(self.compare_list.count()):
            item = self.compare_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                checked_items.append(item.text())

        period_idx = self.combo_period.currentIndex()
        days = 1 if period_idx == 0 else (7 if period_idx == 1 else 30)
        if self._loader is not None and self._loader.isRunning():
            return

        self._loader = StatsLoader(self.vm, days)

        def on_loaded(data):
            self.data = data
            if not self.data:
                return
            self.update_summary()

            self.combo_metric.blockSignals(True)
            self.combo_metric.setCurrentText(saved_metric)
            self.combo_metric.blockSignals(False)

            if saved_metric == "Затраченное время":
                self.combo_time_target.clear()
                self.combo_time_target.addItems(["Задача", "Раздел задач", "Задачи для сравнения", "Разделы для сравнения"])
                self.combo_time_target.setCurrentText(saved_time_target)
                self.on_time_target_changed()
                if "сравнения" in saved_time_target:
                    for i in range(self.compare_list.count()):
                        item = self.compare_list.item(i)
                        if item.text() in checked_items:
                            item.setCheckState(Qt.CheckState.Checked)
                else:
                    if saved_single:
                        idx = self.combo_single_select.findText(saved_single)
                        if idx >= 0:
                            self.combo_single_select.setCurrentIndex(idx)
            elif saved_metric == "Выполнено за период":
                self.combo_time_target.clear()
                self.combo_time_target.addItems(["Задачи", "Разделы"])
                self.combo_time_target.setCurrentText(saved_time_target)
                self.on_period_target_changed()
                if saved_time_target == "Разделы" and saved_single:
                    idx = self.combo_single_select.findText(saved_single)
                    if idx >= 0:
                        self.combo_single_select.setCurrentIndex(idx)

            self.build_chart()

        self._loader.finished.connect(on_loaded)
        self._loader.start()

    def toggle_select_all(self):
        all_checked = True
        for i in range(self.compare_list.count()):
            if self.compare_list.item(i).checkState() != Qt.CheckState.Checked:
                all_checked = False
                break
        new_state = Qt.CheckState.Unchecked if all_checked else Qt.CheckState.Checked
        for i in range(self.compare_list.count()):
            self.compare_list.item(i).setCheckState(new_state)

    def format_time_str(self, sec):
        if sec == 0:
            return "-"
        d = sec // 86400
        h = (sec % 86400) // 3600
        m = (sec % 3600) // 60
        s = sec % 60
        parts = []
        if d > 0:
            parts.append(f"{d} дн")
        if h > 0:
            parts.append(f"{h} ч")
        if m > 0 or (d == 0 and h == 0):
            if s > 0 and m < 5:
                parts.append(f"{m} мин {s} сек")
            else:
                parts.append(f"{m} мин")
        return " ".join(parts) if parts else "< 1 сек"

    def on_metric_changed(self):
        metric = self.combo_metric.currentText()
        self.combo_chart.clear()
        self.combo_time_target.setVisible(False)
        self.combo_period.setVisible(False)
        self.combo_single_select.setVisible(False)
        self.compare_list.setVisible(False)
        self.compare_text.setVisible(False)
        self.btn_select_all.setVisible(False)
        self.lbl_time.setVisible(metric == "Затраченное время")

        if metric == "Задачи по колонкам":
            self.lbl_type.setVisible(True)
            self.combo_chart.setVisible(True)
            self.combo_chart.addItems(["Столбчатая", "Круговая"])
            self.build_chart()
        elif metric == "Выполнено за период":
            self.lbl_type.setVisible(False)
            self.combo_chart.setVisible(False)
            self.combo_period.setVisible(True)
            self.combo_time_target.setVisible(True)
            self.combo_time_target.clear()
            self.combo_time_target.addItems(["Задачи", "Разделы"])
            try:
                self.combo_time_target.currentIndexChanged.disconnect()
            except:
                pass
            self.combo_time_target.currentIndexChanged.connect(self.on_period_target_changed)
            self.on_period_target_changed()
        elif metric == "Затраченное время":
            self.lbl_type.setVisible(False)
            self.combo_chart.setVisible(False)
            self.combo_time_target.setVisible(True)
            self.combo_time_target.clear()
            self.combo_time_target.addItems(["Задача", "Раздел задач", "Задачи для сравнения", "Разделы для сравнения"])
            try:
                self.combo_time_target.currentIndexChanged.disconnect()
            except:
                pass
            self.combo_time_target.currentIndexChanged.connect(self.on_time_target_changed)
            self.on_time_target_changed()

    def on_period_target_changed(self):
        target = self.combo_time_target.currentText()
        # Скрываем куб и список сравнения — они нужны только для "сравнения"
        self.compare_text.setVisible(False)
        self.compare_list.setVisible(False)
        self.btn_select_all.setVisible(False)

        if target == "Задачи":
            self.combo_single_select.setVisible(False)
        else:
            self.combo_single_select.setVisible(True)
            self.combo_single_select.clear()
            for s in self.data.get("sections_list", []):
                self.combo_single_select.addItem(s["name"], s["id"])
        self.build_chart()

    def on_time_target_changed(self):
        target = self.combo_time_target.currentText()
        self.combo_single_select.clear()
        self.compare_list.clear()

        if target in ["Задача", "Раздел задач"]:
            self.combo_single_select.setVisible(True)
            self.compare_list.setVisible(False)
            self.compare_text.setVisible(False)
            self.btn_select_all.setVisible(False)
            if target == "Задача":
                for item_name in self.data.get("tasks_time", {}).keys():
                    self.combo_single_select.addItem(item_name, item_name)
            else:
                for item_name in self.data.get("sections_time", {}).keys():
                    self.combo_single_select.addItem(item_name, item_name)
        elif "сравнения" in target:
            self.combo_single_select.setVisible(False)
            self.compare_list.setVisible(True)
            self.compare_text.setVisible(True)
            self.btn_select_all.setVisible(True)
            items = self.data.get("tasks_time", {}).keys() if "Задачи" in target else self.data.get("sections_time", {}).keys()
            for item_name in items:
                item = QListWidgetItem(item_name)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Unchecked)
                self.compare_list.addItem(item)
        self.build_chart()

    def update_summary(self):
        summary = self.data.get("summary", {})
        self.lbl_total.setText(f"Всего задач: {summary.get('total', 0)}")
        self.lbl_in_progress.setText(f"В работе: {summary.get('in_progress', 0)}")
        self.lbl_done.setText(f"Выполнено: {summary.get('done', 0)}")

    def _apply_theme_colors(self, ax):
        """Применяет цвета темы к осям графика."""
        window = self.window()
        is_dark = False
        if window:
            bg = window.palette().color(QPalette.ColorRole.Window)
            is_dark = bg.lightness() < 128
        bg_color = '#1E1E1E' if is_dark else '#FFFFFF'
        text_color = '#E0E0E0' if is_dark else '#212529'

        self.figure.patch.set_facecolor(bg_color)
        ax.set_facecolor(bg_color)
        ax.tick_params(colors=text_color)
        for lbl in [ax.xaxis.label, ax.yaxis.label, ax.title]:
            lbl.set_color(text_color)
        for spine in ax.spines.values():
            spine.set_color(text_color)

        # Перекрашиваем куб под тему
        self.compare_text.setStyleSheet(
            f"QTextEdit#compare_text {{ background:{bg_color}; color:{text_color}; "
            f"border:1px solid #444; border-radius:4px; }}"
        )

    def _set_integer_yticks(self, ax, max_val):
        """Целочисленные деления оси Y без импорта plt."""
        if max_val <= 0:
            max_val = 1
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_ylim(0, max_val + 1)

    def build_chart(self):
        if not self.data:
            return

        # Очищаем figure (размер НЕ меняем — он зафиксирован в __init__)
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        self._apply_theme_colors(ax)

        metric = self.combo_metric.currentText()
        self.lbl_time.setText("Затраченное время: -")

        # ═══════════════════════════════════════════════════════
        # 1. ЗАДАЧИ ПО КОЛОНКАМ
        # ═══════════════════════════════════════════════════════
        if metric == "Задачи по колонкам":
            d = {k: v for k, v in self.data.get("tasks_by_column", {}).items() if v > 0}
            if not d:
                ax.text(0.5, 0.5, "Нет данных о задачах", ha='center', va='center',
                        color='red', fontsize=14)
            else:
                if self.combo_chart.currentText() == "Круговая":
                    ax.pie(d.values(), labels=d.keys(), autopct='%1.0f%%',
                           textprops={'color': ax.xaxis.label.get_color()})
                else:
                    ax.bar(list(d.keys()), list(d.values()), width=0.5, color='#F97316')
                    ax.set_ylabel("Количество задач")
                    ax.set_xticks(range(len(d)))
                    ax.set_xticklabels(list(d.keys()), rotation=45, ha='right', fontsize=9)
                    self._set_integer_yticks(ax, max(d.values()))

        # ═══════════════════════════════════════════════════════
        # 2. ВЫПОЛНЕНО ЗА ПЕРИОД
        # ═══════════════════════════════════════════════════════
        elif metric == "Выполнено за период":
            self.compare_text.setVisible(False)
            target = self.combo_time_target.currentText()

            if target == "Задачи":
                d = self.data.get("completed_by_days", {})
                if not d or sum(d.values()) == 0:
                    ax.text(0.5, 0.5, "Нет выполненных задач за период",
                            ha='center', va='center', color='red', fontsize=14)
                else:
                    keys = list(d.keys())
                    vals = list(d.values())
                    ax.bar(range(len(keys)), vals, width=0.6, color='#F97316')
                    ax.set_xticks(range(len(keys)))
                    ax.set_xticklabels(keys, rotation=45, ha='right', fontsize=8)
                    ax.set_title("Выполнено задач по дням", fontsize=11)
                    ax.set_ylabel("Количество задач", fontsize=10)
                    self._set_integer_yticks(ax, max(vals))
            else:
                d = self.data.get("completed_by_sections", {})
                sel = self.combo_single_select.currentText()
                if sel and sel != "Все разделы":
                    d = {sel: d.get(sel, 0)}
                if not d or sum(d.values()) == 0:
                    ax.text(0.5, 0.5, "Нет выполненных задач за период",
                            ha='center', va='center', color='red', fontsize=14)
                else:
                    ax.bar(list(d.keys()), list(d.values()), width=0.5, color='#F97316')
                    ax.set_ylabel("Количество задач")
                    ax.set_xticks(range(len(d)))
                    ax.set_xticklabels(list(d.keys()), rotation=45, ha='right', fontsize=9)
                    self._set_integer_yticks(ax, max(d.values()))

        # ═══════════════════════════════════════════════════════
        # 3. ЗАТРАЧЕННОЕ ВРЕМЯ
        # ═══════════════════════════════════════════════════════
        elif metric == "Затраченное время":
            target = self.combo_time_target.currentText()

            if "сравнения" in target:
                selected = [self.compare_list.item(i).text()
                            for i in range(self.compare_list.count())
                            if self.compare_list.item(i).checkState() == Qt.CheckState.Checked]
                if len(selected) < 2:
                    ax.text(0.5, 0.5, "Выберите 2+ элемента", ha='center', va='center',
                            color='red', fontsize=14)
                    self.compare_text.clear()
                    self.canvas.draw()
                    return

                raw = (self.data.get("tasks_time", {}) if "Задачи" in target
                       else self.data.get("sections_time", {}))
                filt = {k: raw.get(k, 0) for k in selected}
                if sum(filt.values()) == 0:
                    ax.text(0.5, 0.5, "Нет данных о времени", ha='center', va='center',
                            color='red', fontsize=14)
                else:
                    if max(filt.values()) >= 3600:
                        unit = "Время (в часах)"
                        plot = {k: round(v / 3600, 2) for k, v in filt.items()}
                    else:
                        unit = "Время (в минутах)"
                        plot = {k: round(v / 60, 1) for k, v in filt.items()}
                    ax.bar(list(plot.keys()), list(plot.values()), width=0.5, color='#F97316')
                    ax.set_ylabel(unit)
                    ax.set_xticks(range(len(plot)))
                    ax.set_xticklabels(list(plot.keys()), rotation=45, ha='right', fontsize=9)
                    self.lbl_time.setText(f"Общее время: {self.format_time_str(sum(filt.values()))}")
                    lines = ["<b>Сравнение:</b>"] + [f"{k}: {self.format_time_str(v)}" for k, v in filt.items()]
                    self.compare_text.setHtml("<br>".join(lines))
                    self.compare_text.setVisible(True)
            else:
                self.compare_text.setVisible(False)
                sel = self.combo_single_select.currentText()
                raw = (self.data.get("tasks_time", {}) if target == "Задача"
                       else self.data.get("sections_time", {}))
                sec = raw.get(sel, 0)
                if sec == 0:
                    ax.text(0.5, 0.5, "Нет данных о времени", ha='center', va='center',
                            color='red', fontsize=14)
                else:
                    self.lbl_time.setText(f"Время ({sel}): {self.format_time_str(sec)}")
                    if sec >= 3600:
                        ax.bar([sel], [round(sec / 3600, 2)], width=0.3, color='#F97316')
                        ax.set_ylabel("Время (в часах)")
                    else:
                        ax.bar([sel], [round(sec / 60, 1)], width=0.3, color='#F97316')
                        ax.set_ylabel("Время (в минутах)")
                    ax.set_xticks([0])
                    ax.set_xticklabels([sel], rotation=45, ha='right', fontsize=9)

        # Финальная отрисовка
        self.figure.tight_layout()
        self.figure.subplots_adjust(bottom=0.22, right=0.95, left=0.12)
        self.canvas.draw()