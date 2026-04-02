import sys
import sqlite3
from datetime import datetime, timedelta
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas


class Database:
    def __init__(self, db_name="construction_crm.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.init_tables()
    
    def init_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT CHECK(type IN ('individual', 'company')) DEFAULT 'company',
                phone TEXT,
                email TEXT,
                address TEXT,
                inn TEXT,
                contact_person TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                client_id INTEGER,
                address TEXT,
                status TEXT CHECK(status IN ('planning', 'active', 'paused', 'completed', 'cancelled')) DEFAULT 'planning',
                start_date DATE,
                end_date DATE,
                total_budget REAL DEFAULT 0,
                spent_budget REAL DEFAULT 0,
                description TEXT,
                FOREIGN KEY (client_id) REFERENCES clients(id)
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS finances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                type TEXT CHECK(type IN ('income', 'expense')) NOT NULL,
                category TEXT,
                amount REAL NOT NULL,
                date DATE DEFAULT CURRENT_DATE,
                description TEXT,
                status TEXT CHECK(status IN ('planned', 'completed', 'cancelled')) DEFAULT 'planned',
                FOREIGN KEY (project_id) REFERENCES projects(id)
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS contractors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT,
                specialization TEXT,
                phone TEXT,
                email TEXT,
                rating INTEGER CHECK(rating BETWEEN 1 AND 5),
                price_category TEXT CHECK(price_category IN ('economy', 'standard', 'premium')) DEFAULT 'standard'
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                title TEXT NOT NULL,
                description TEXT,
                contractor_id INTEGER,
                start_date DATE,
                end_date DATE,
                status TEXT CHECK(status IN ('pending', 'in_progress', 'completed', 'delayed')) DEFAULT 'pending',
                priority INTEGER CHECK(priority BETWEEN 1 AND 3) DEFAULT 2,
                budget_allocated REAL DEFAULT 0,
                FOREIGN KEY (project_id) REFERENCES projects(id),
                FOREIGN KEY (contractor_id) REFERENCES contractors(id)
            )
        ''')
        
        self.conn.commit()
    
    def execute(self, query, params=()):
        self.cursor.execute(query, params)
        self.conn.commit()
        return self.cursor
    
    def fetchall(self, query, params=()):
        self.cursor.execute(query, params)
        return self.cursor.fetchall()
    
    def fetchone(self, query, params=()):
        self.cursor.execute(query, params)
        return self.cursor.fetchone()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.setWindowTitle("СтройCRM Pro")
        self.setGeometry(100, 100, 1600, 900)
        
        self.apply_styles()
        
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        layout = QVBoxLayout(self.central_widget)
        
        header = QLabel("🏗️ ALEKSTROY - Управление строительными проектами")
        header.setObjectName("header")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(header)
        
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        
        self.tabs.addTab(self.create_dashboard_tab(), "📊 Дашборд")
        self.tabs.addTab(self.create_clients_tab(), "👥 Клиенты")
        self.tabs.addTab(self.create_projects_tab(), "🏗️ Проекты")
        self.tabs.addTab(self.create_finance_tab(), "💰 Финансы")
        self.tabs.addTab(self.create_contractors_tab(), "🔧 Подрядчики")
        self.tabs.addTab(self.create_tasks_tab(), "📋 Задачи")
        
        layout.addWidget(self.tabs)
        
        self.statusBar().showMessage("Готово к работе")
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_dashboard)
        self.timer.start(30000)
        
        self.update_dashboard()
    
    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f6fa;
            }
            QLabel#header {
                font-size: 24px;
                font-weight: bold;
                color: #2c3e50;
                padding: 15px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3498db, stop:1 #2980b9);
                color: white;
                border-radius: 8px;
            }
            QTabWidget::pane {
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                background: white;
            }
            QTabBar::tab {
                padding: 12px 24px;
                margin-right: 4px;
                background: #ecf0f1;
                border-radius: 6px 6px 0 0;
                font-weight: bold;
                color: #7f8c8d;
            }
            QTabBar::tab:selected {
                background: #3498db;
                color: white;
            }
            QPushButton {
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
                border: none;
            }
            QPushButton#primary {
                background-color: #3498db;
                color: white;
            }
            QPushButton#primary:hover {
                background-color: #2980b9;
            }
            QPushButton#success {
                background-color: #27ae60;
                color: white;
            }
            QPushButton#success:hover {
                background-color: #219a52;
            }
            QPushButton#danger {
                background-color: #e74c3c;
                color: white;
            }
            QPushButton#danger:hover {
                background-color: #c0392b;
            }
            QPushButton#warning {
                background-color: #f39c12;
                color: white;
            }
            QPushButton#warning:hover {
                background-color: #d68910;
            }
            QTableWidget {
                border: 1px solid #bdc3c7;
                border-radius: 6px;
                gridline-color: #ecf0f1;
                font-size: 12px;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
            QHeaderView::section {
                background-color: #2c3e50;
                color: white;
                padding: 12px;
                font-weight: bold;
                font-size: 13px;
                border: none;
            }
            QLineEdit, QComboBox, QDateEdit, QTextEdit {
                padding: 8px;
                border: 2px solid #bdc3c7;
                border-radius: 6px;
                background: white;
            }
            QLineEdit:focus, QComboBox:focus {
                border-color: #3498db;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #2c3e50;
            }
        """)
    
    def setup_table(self, table, headers, stretch_column=None):
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.setStyleSheet("""
            QTableWidget {
                alternate-background-color: #f8f9fa;
            }
        """)
        
        if stretch_column is not None:
            table.horizontalHeader().setStretchLastSection(True)
        else:
            table.horizontalHeader().setStretchLastSection(False)
        
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    
    def create_kpi_card(self, title, value, color):
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: white;
                border-radius: 12px;
                border-left: 5px solid {color};
                padding: 20px;
            }}
        """)
        card.setMinimumHeight(120)
        
        layout = QVBoxLayout(card)
        
        title_label = QLabel(title)
        title_label.setStyleSheet("color: #7f8c8d; font-size: 14px; border: none;")
        layout.addWidget(title_label)
        
        value_label = QLabel(value)
        value_label.setObjectName("value")
        value_label.setStyleSheet(f"color: {color}; font-size: 28px; font-weight: bold; border: none;")
        layout.addWidget(value_label)
        
        return card
    
    def create_dashboard_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        project_select_layout = QHBoxLayout()
        
        project_label = QLabel("📁 Проект:")
        project_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        
        self.project_filter_combo = QComboBox()
        self.project_filter_combo.setMinimumWidth(400)
        self.project_filter_combo.addItem("📊 Все проекты (общая сводка)", None)
        self.project_filter_combo.currentIndexChanged.connect(self.on_project_selected)
        
        self.refresh_projects_btn = QPushButton("🔄 Обновить список")
        self.refresh_projects_btn.setObjectName("primary")
        self.refresh_projects_btn.clicked.connect(self.load_project_filter)
        
        project_select_layout.addWidget(project_label)
        project_select_layout.addWidget(self.project_filter_combo, stretch=1)
        project_select_layout.addWidget(self.refresh_projects_btn)
        
        layout.addLayout(project_select_layout)
        
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #bdc3c7;")
        layout.addWidget(line)
        
        self.kpi_title = QLabel("📈 Общая статистика")
        self.kpi_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50; margin-top: 10px;")
        layout.addWidget(self.kpi_title)
        
        kpi_layout = QHBoxLayout()
        
        self.kpi_cards = {}
        kpi_data = [
            ("Бюджет проекта", "#3498db", "total_budget"),
            ("Потрачено", "#e74c3c", "spent"),
            ("Остаток", "#27ae60", "remaining"),
            ("Прибыль/Убыток", "#9b59b6", "profit")
        ]
        
        for title, color, key in kpi_data:
            card = self.create_kpi_card(title, "0 ₽", color)
            kpi_layout.addWidget(card)
            self.kpi_cards[key] = card.findChild(QLabel, "value")
        
        layout.addLayout(kpi_layout)
        
        self.project_details_group = QGroupBox("📋 Детали проекта")
        details_layout = QFormLayout(self.project_details_group)
        
        self.detail_client = QLabel("-")
        self.detail_status = QLabel("-")
        self.detail_dates = QLabel("-")
        self.detail_progress = QProgressBar()
        self.detail_progress.setMaximum(100)
        self.detail_progress.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                text-align: center;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                border-radius: 3px;
            }
        """)
        
        details_layout.addRow("Клиент:", self.detail_client)
        details_layout.addRow("Статус:", self.detail_status)
        details_layout.addRow("Сроки:", self.detail_dates)
        details_layout.addRow("Прогресс:", self.detail_progress)
        
        self.project_details_group.setVisible(False)
        layout.addWidget(self.project_details_group)
        
        bottom_layout = QHBoxLayout()
        
        chart_group = QGroupBox("💹 Финансовый анализ")
        chart_layout = QVBoxLayout(chart_group)
        
        self.figure = plt.figure(figsize=(6, 4))
        self.canvas = FigureCanvas(self.figure)
        chart_layout.addWidget(self.canvas)
        
        bottom_layout.addWidget(chart_group, stretch=2)
        
        deadlines_group = QGroupBox("🔥 Срочные задачи")
        deadlines_layout = QVBoxLayout(deadlines_group)
        
        self.deadlines_list = QListWidget()
        self.deadlines_list.setMaximumHeight(300)
        deadlines_layout.addWidget(self.deadlines_list)
        
        bottom_layout.addWidget(deadlines_group, stretch=1)
        
        layout.addLayout(bottom_layout)
        
        self.load_project_filter()
        
        return widget
    
    def load_project_filter(self):
        current = self.project_filter_combo.currentData()
        self.project_filter_combo.clear()
        self.project_filter_combo.addItem("📊 Все проекты (общая сводка)", None)
        
        projects = self.db.fetchall("SELECT id, name FROM projects ORDER BY name")
        for pid, name in projects:
            self.project_filter_combo.addItem(name, pid)
        
        if current:
            index = self.project_filter_combo.findData(current)
            if index >= 0:
                self.project_filter_combo.setCurrentIndex(index)
    
    def on_project_selected(self):
        project_id = self.project_filter_combo.currentData()
        
        if project_id is None:
            self.kpi_title.setText("📈 Общая статистика по всем проектам")
            self.project_details_group.setVisible(False)
            self.update_dashboard_general()
        else:
            self.kpi_title.setText(f"📈 Проект: {self.project_filter_combo.currentText()}")
            self.project_details_group.setVisible(True)
            self.update_dashboard_project(project_id)
    
    def update_dashboard(self):
        project_id = self.project_filter_combo.currentData()
        
        if project_id is None:
            self.update_dashboard_general()
        else:
            self.update_dashboard_project(project_id)
    
    def update_dashboard_general(self):
        total_budget = self.db.fetchone("SELECT COALESCE(SUM(total_budget), 0) FROM projects")[0]
        
        total_income = self.db.fetchone(
            "SELECT COALESCE(SUM(amount), 0) FROM finances WHERE type='income' AND status='completed'"
        )[0]
        
        total_expense = self.db.fetchone(
            "SELECT COALESCE(SUM(amount), 0) FROM finances WHERE type='expense' AND status='completed'"
        )[0]
        
        profit = total_income - total_expense
        
        self.kpi_cards["total_budget"].setText(f"{total_budget:,.0f} ₽")
        self.kpi_cards["spent"].setText(f"{total_expense:,.0f} ₽")
        self.kpi_cards["remaining"].setText(f"{total_budget - total_expense:,.0f} ₽")
        
        profit_text = f"+{profit:,.0f} ₽" if profit >= 0 else f"{profit:,.0f} ₽"
        self.kpi_cards["profit"].setText(profit_text)
        
        color = "#27ae60" if profit >= 0 else "#e74c3c"
        self.kpi_cards["profit"].setStyleSheet(f"color: {color}; font-size: 28px; font-weight: bold; border: none;")
        
        self.update_finance_chart_general()
        self.update_deadlines_general()
    
    def update_dashboard_project(self, project_id):
        project = self.db.fetchone("""
            SELECT p.name, c.name, p.status, p.start_date, p.end_date, 
                   p.total_budget, p.description
            FROM projects p
            LEFT JOIN clients c ON p.client_id = c.id
            WHERE p.id = ?
        """, (project_id,))
        
        if not project:
            return
        
        name, client, status, start_date, end_date, budget, desc = project
        
        status_ru = {
            'planning': 'Планирование',
            'active': 'Активен',
            'paused': 'Приостановлен',
            'completed': 'Завершён',
            'cancelled': 'Отменён'
        }.get(status, status)
        
        self.detail_client.setText(client or "Не указан")
        self.detail_status.setText(status_ru)
        self.detail_dates.setText(f"{start_date or '?'} → {end_date or '?'}")
        
        total_tasks = self.db.fetchone("SELECT COUNT(*) FROM tasks WHERE project_id=?", (project_id,))[0]
        completed_tasks = self.db.fetchone(
            "SELECT COUNT(*) FROM tasks WHERE project_id=? AND status='completed'", (project_id,)
        )[0]
        
        progress = int((completed_tasks / total_tasks * 100)) if total_tasks > 0 else 0
        self.detail_progress.setValue(progress)
        self.detail_progress.setFormat(f"{progress}% ({completed_tasks}/{total_tasks} задач)")
        
        income = self.db.fetchone(
            "SELECT COALESCE(SUM(amount), 0) FROM finances WHERE project_id=? AND type='income' AND status='completed'",
            (project_id,)
        )[0]
        
        expense = self.db.fetchone(
            "SELECT COALESCE(SUM(amount), 0) FROM finances WHERE project_id=? AND type='expense' AND status='completed'",
            (project_id,)
        )[0]
        
        remaining = budget - expense
        profit = income - expense
        
        self.kpi_cards["total_budget"].setText(f"{budget:,.0f} ₽")
        self.kpi_cards["spent"].setText(f"{expense:,.0f} ₽")
        self.kpi_cards["remaining"].setText(f"{remaining:,.0f} ₽")
        
        profit_text = f"+{profit:,.0f} ₽" if profit >= 0 else f"{profit:,.0f} ₽"
        self.kpi_cards["profit"].setText(profit_text)
        
        color = "#27ae60" if profit >= 0 else "#e74c3c"
        self.kpi_cards["profit"].setStyleSheet(f"color: {color}; font-size: 28px; font-weight: bold; border: none;")
        
        self.update_finance_chart_project(project_id)
        self.update_deadlines_project(project_id)
    
    def update_finance_chart_general(self):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        data = self.db.fetchall("""
            SELECT strftime('%Y-%m', date) as month,
                   SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
                   SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense
            FROM finances
            WHERE date >= date('now', '-6 months')
            GROUP BY month
            ORDER BY month
        """)
        
        if data:
            months = [d[0] for d in data]
            incomes = [d[1]/1000 for d in data]
            expenses = [d[2]/1000 for d in data]
            
            x = range(len(months))
            width = 0.35
            
            ax.bar([i - width/2 for i in x], incomes, width, label='Доходы', color='#27ae60')
            ax.bar([i + width/2 for i in x], expenses, width, label='Расходы', color='#e74c3c')
            
            ax.set_xlabel('Месяц')
            ax.set_ylabel('Тыс. ₽')
            ax.set_title('Финансы за 6 месяцев (все проекты)')
            ax.set_xticks(x)
            ax.set_xticklabels(months, rotation=45)
            ax.legend()
        
        self.canvas.draw()
    
    def update_finance_chart_project(self, project_id):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        
        data = self.db.fetchall("""
            SELECT strftime('%Y-%m', date) as month,
                   SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
                   SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense
            FROM finances
            WHERE project_id = ? AND date >= date('now', '-12 months')
            GROUP BY month
            ORDER BY month
        """, (project_id,))
        
        if data:
            months = [d[0] for d in data]
            incomes = [d[1]/1000 for d in data]
            expenses = [d[2]/1000 for d in data]
            
            x = range(len(months))
            width = 0.35
            
            ax.bar([i - width/2 for i in x], incomes, width, label='Доходы', color='#27ae60')
            ax.bar([i + width/2 for i in x], expenses, width, label='Расходы', color='#e74c3c')
            
            ax.set_xlabel('Месяц')
            ax.set_ylabel('Тыс. ₽')
            ax.set_title(f'Финансы по проекту')
            ax.set_xticks(x)
            ax.set_xticklabels(months, rotation=45)
            ax.legend()
        else:
            ax.text(0.5, 0.5, 'Нет финансовых данных\nпо этому проекту', 
                   ha='center', va='center', transform=ax.transAxes, fontsize=12)
            ax.set_title('Финансы по проекту')
        
        self.canvas.draw()
    
    def update_deadlines_general(self):
        self.deadlines_list.clear()
        
        tasks = self.db.fetchall("""
            SELECT t.title, p.name, t.end_date, t.status
            FROM tasks t
            JOIN projects p ON t.project_id = p.id
            WHERE t.end_date <= date('now', '+7 days')
            AND t.status != 'completed'
            ORDER BY t.end_date
            LIMIT 20
        """)
        
        for task in tasks:
            title, project, date, status = task
            item_text = f"{date} | [{project}] {title}"
            item = QListWidgetItem(item_text)
            
            if status == 'delayed':
                item.setBackground(QColor('#ffebee'))
                item.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxCritical))
            else:
                item.setBackground(QColor('#fff3e0'))
            
            self.deadlines_list.addItem(item)
    
    def update_deadlines_project(self, project_id):
        self.deadlines_list.clear()
        
        tasks = self.db.fetchall("""
            SELECT t.title, t.end_date, t.status, c.name as contractor
            FROM tasks t
            LEFT JOIN contractors c ON t.contractor_id = c.id
            WHERE t.project_id = ?
            AND t.status != 'completed'
            ORDER BY 
                CASE t.status 
                    WHEN 'delayed' THEN 1 
                    WHEN 'in_progress' THEN 2 
                    ELSE 3 
                END,
                t.end_date
            LIMIT 20
        """, (project_id,))
        
        for task in tasks:
            title, date, status, contractor = task
            contractor_text = f" ({contractor})" if contractor else ""
            status_icon = "🔴" if status == 'delayed' else "🟡" if status == 'in_progress' else "⚪"
            item_text = f"{status_icon} {date} | {title}{contractor_text}"
            item = QListWidgetItem(item_text)
            
            if status == 'delayed':
                item.setBackground(QColor('#ffebee'))
            elif status == 'in_progress':
                item.setBackground(QColor('#e3f2fd'))
            
            self.deadlines_list.addItem(item)
    
    def create_clients_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        toolbar = QHBoxLayout()
        
        add_btn = QPushButton("➕ Добавить клиента")
        add_btn.setObjectName("success")
        add_btn.clicked.connect(self.add_client)
        
        delete_btn = QPushButton("🗑️ Удалить выбранного")
        delete_btn.setObjectName("danger")
        delete_btn.clicked.connect(self.delete_client)
        
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.setObjectName("primary")
        refresh_btn.clicked.connect(self.load_clients)
        
        search_input = QLineEdit()
        search_input.setPlaceholderText("🔍 Поиск клиентов...")
        search_input.textChanged.connect(self.search_clients)
        
        toolbar.addWidget(add_btn)
        toolbar.addWidget(delete_btn)
        toolbar.addWidget(refresh_btn)
        toolbar.addStretch()
        toolbar.addWidget(search_input)
        
        layout.addLayout(toolbar)
        
        self.clients_table = QTableWidget()
        self.setup_table(self.clients_table, 
                        ["ID", "Название", "Тип", "Телефон", "Email", "Контактное лицо"],
                        stretch_column=5)
        self.clients_table.doubleClicked.connect(self.edit_client)
        
        layout.addWidget(self.clients_table)
        self.load_clients()
        
        return widget
    
    def load_clients(self):
        clients = self.db.fetchall("SELECT * FROM clients ORDER BY created_at DESC")
        self.clients_table.setRowCount(len(clients))
        
        for i, client in enumerate(clients):
            for j in range(6):
                item = QTableWidgetItem(str(client[j]))
                self.clients_table.setItem(i, j, item)
        
        self.clients_table.resizeColumnsToContents()
        self.clients_table.setColumnWidth(0, 60)
    
    def search_clients(self, text):
        if not text:
            self.load_clients()
            return
        
        clients = self.db.fetchall(
            "SELECT * FROM clients WHERE name LIKE ? OR phone LIKE ? OR email LIKE ?",
            (f"%{text}%", f"%{text}%", f"%{text}%")
        )
        self.update_clients_table(clients)
    
    def update_clients_table(self, clients):
        self.clients_table.setRowCount(len(clients))
        for i, client in enumerate(clients):
            for j in range(6):
                self.clients_table.setItem(i, j, QTableWidgetItem(str(client[j])))
        self.clients_table.resizeColumnsToContents()
    
    def add_client(self):
        dialog = ClientDialog(self.db, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_clients()
            self.update_dashboard()
    
    def edit_client(self, index):
        row = index.row()
        client_id = int(self.clients_table.item(row, 0).text())
        dialog = ClientDialog(self.db, self, client_id)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_clients()
    
    def delete_client(self):
        selected = self.clients_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите клиента для удаления")
            return
        
        row = selected[0].row()
        client_id = int(self.clients_table.item(row, 0).text())
        client_name = self.clients_table.item(row, 1).text()
        
        projects_count = self.db.fetchone(
            "SELECT COUNT(*) FROM projects WHERE client_id = ?", (client_id,)
        )[0]
        
        if projects_count > 0:
            reply = QMessageBox.question(
                self, "Подтверждение",
                f"У клиента '{client_name}' есть {projects_count} проект(ов).\n"
                f"Удалить клиента и все связанные проекты, финансы и задачи?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
        else:
            reply = QMessageBox.question(
                self, "Подтверждение",
                f"Удалить клиента '{client_name}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.execute("""
                    DELETE FROM tasks WHERE project_id IN 
                    (SELECT id FROM projects WHERE client_id = ?)
                """, (client_id,))
                
                self.db.execute("""
                    DELETE FROM finances WHERE project_id IN 
                    (SELECT id FROM projects WHERE client_id = ?)
                """, (client_id,))
                
                self.db.execute("DELETE FROM projects WHERE client_id = ?", (client_id,))
                self.db.execute("DELETE FROM clients WHERE id = ?", (client_id,))
                
                self.load_clients()
                self.update_dashboard()
                self.statusBar().showMessage(f"Клиент '{client_name}' удалён", 3000)
                
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить клиента:\n{str(e)}")
    
    def create_projects_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        toolbar = QHBoxLayout()
        
        add_btn = QPushButton("➕ Новый проект")
        add_btn.setObjectName("success")
        add_btn.clicked.connect(self.add_project)
        
        delete_btn = QPushButton("🗑️ Удалить выбранный")
        delete_btn.setObjectName("danger")
        delete_btn.clicked.connect(self.delete_project)
        
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.setObjectName("primary")
        refresh_btn.clicked.connect(self.load_projects)
        
        filter_combo = QComboBox()
        filter_combo.addItems(["Все статусы", "Планирование", "Активные", "Приостановлены", "Завершены"])
        filter_combo.currentTextChanged.connect(self.filter_projects)
        
        toolbar.addWidget(add_btn)
        toolbar.addWidget(delete_btn)
        toolbar.addWidget(refresh_btn)
        toolbar.addWidget(filter_combo)
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        self.projects_table = QTableWidget()
        self.setup_table(self.projects_table,
                        ["ID", "Название", "Клиент", "Адрес", "Статус", "Бюджет", "Прогресс"],
                        stretch_column=6)
        self.projects_table.doubleClicked.connect(self.edit_project)
        
        layout.addWidget(self.projects_table)
        self.load_projects()
        
        return widget
    
    def load_projects(self):
        projects = self.db.fetchall("""
            SELECT p.id, p.name, c.name, p.address, p.status, p.total_budget,
                   ROUND((julianday('now') - julianday(p.start_date)) / 
                   NULLIF(julianday(p.end_date) - julianday(p.start_date), 0) * 100, 1)
            FROM projects p
            LEFT JOIN clients c ON p.client_id = c.id
            ORDER BY p.start_date DESC
        """)
        
        self.projects_table.setRowCount(len(projects))
        for i, proj in enumerate(projects):
            for j in range(7):
                value = proj[j]
                if j == 4:
                    value = self.translate_status(value)
                elif j == 5:
                    value = f"{value:,.0f} ₽" if value else "0 ₽"
                elif j == 6:
                    value = f"{value}%" if value else "0%"
                
                item = QTableWidgetItem(str(value))
                self.projects_table.setItem(i, j, item)
        
        self.projects_table.resizeColumnsToContents()
        self.projects_table.setColumnWidth(0, 60)
    
    def translate_status(self, status):
        statuses = {
            'planning': 'Планирование',
            'active': 'Активен',
            'paused': 'Приостановлен',
            'completed': 'Завершён',
            'cancelled': 'Отменён'
        }
        return statuses.get(status, status)
    
    def filter_projects(self, filter_text):
        if filter_text == "Все статусы":
            self.load_projects()
            return
        
        status_map = {
            "Планирование": "planning",
            "Активные": "active",
            "Приостановлены": "paused",
            "Завершены": "completed"
        }
        
        status = status_map.get(filter_text)
        if status:
            projects = self.db.fetchall("""
                SELECT p.id, p.name, c.name, p.address, p.status, p.total_budget,
                       ROUND((julianday('now') - julianday(p.start_date)) / 
                       NULLIF(julianday(p.end_date) - julianday(p.start_date), 0) * 100, 1)
                FROM projects p
                LEFT JOIN clients c ON p.client_id = c.id
                WHERE p.status = ?
                ORDER BY p.start_date DESC
            """, (status,))
            
            self.projects_table.setRowCount(len(projects))
            for i, proj in enumerate(projects):
                for j in range(7):
                    value = proj[j]
                    if j == 4:
                        value = self.translate_status(value)
                    elif j == 5:
                        value = f"{value:,.0f} ₽" if value else "0 ₽"
                    elif j == 6:
                        value = f"{value}%" if value else "0%"
                    
                    self.projects_table.setItem(i, j, QTableWidgetItem(str(value)))
            
            self.projects_table.resizeColumnsToContents()
    
    def add_project(self):
        dialog = ProjectDialog(self.db, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_projects()
            self.update_dashboard()
    
    def edit_project(self, index):
        row = index.row()
        project_id = int(self.projects_table.item(row, 0).text())
        dialog = ProjectDialog(self.db, self, project_id)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_projects()
    
    def delete_project(self):
        selected = self.projects_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите проект для удаления")
            return
        
        row = selected[0].row()
        project_id = int(self.projects_table.item(row, 0).text())
        project_name = self.projects_table.item(row, 1).text()
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить проект '{project_name}'?\n\n"
            f"Будут удалены все связанные финансы и задачи!",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.execute("DELETE FROM tasks WHERE project_id = ?", (project_id,))
                self.db.execute("DELETE FROM finances WHERE project_id = ?", (project_id,))
                self.db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
                
                self.load_projects()
                self.update_dashboard()
                self.statusBar().showMessage(f"Проект '{project_name}' удалён", 3000)
                
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить проект:\n{str(e)}")
    
    def create_finance_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        toolbar = QHBoxLayout()
        
        add_income = QPushButton("➕ Доход")
        add_income.setObjectName("success")
        add_income.clicked.connect(lambda: self.add_transaction('income'))
        
        add_expense = QPushButton("➕ Расход")
        add_expense.setObjectName("danger")
        add_expense.clicked.connect(lambda: self.add_transaction('expense'))
        
        delete_btn = QPushButton("🗑️ Удалить запись")
        delete_btn.setObjectName("warning")
        delete_btn.clicked.connect(self.delete_finance)
        
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.setObjectName("primary")
        refresh_btn.clicked.connect(self.load_finances)
        
        toolbar.addWidget(add_income)
        toolbar.addWidget(add_expense)
        toolbar.addWidget(delete_btn)
        toolbar.addWidget(refresh_btn)
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        self.finance_table = QTableWidget()
        self.setup_table(self.finance_table,
                        ["ID", "Дата", "Проект", "Тип", "Категория", "Сумма", "Статус"],
                        stretch_column=6)
        
        layout.addWidget(self.finance_table)
        self.load_finances()
        
        return widget
    
    def load_finances(self):
        finances = self.db.fetchall("""
            SELECT f.id, f.date, p.name, f.type, f.category, f.amount, f.status
            FROM finances f
            LEFT JOIN projects p ON f.project_id = p.id
            ORDER BY f.date DESC
            LIMIT 100
        """)
        
        self.finance_table.setRowCount(len(finances))
        for i, fin in enumerate(finances):
            for j in range(7):
                value = fin[j]
                if j == 3:
                    value = "Доход" if value == 'income' else "Расход"
                elif j == 5:
                    color = "green" if fin[3] == 'income' else "red"
                    value = f"+{value:,.0f} ₽" if fin[3] == 'income' else f"-{value:,.0f} ₽"
                    item = QTableWidgetItem(value)
                    item.setForeground(QColor(color))
                    self.finance_table.setItem(i, j, item)
                    continue
                
                self.finance_table.setItem(i, j, QTableWidgetItem(str(value)))
        
        self.finance_table.resizeColumnsToContents()
        self.finance_table.setColumnWidth(0, 60)
    
    def add_transaction(self, type_):
        dialog = FinanceDialog(self.db, self, type_)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_finances()
            self.update_dashboard()
    
    def delete_finance(self):
        selected = self.finance_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите запись для удаления")
            return
        
        row = selected[0].row()
        finance_id = int(self.finance_table.item(row, 0).text())
        amount = self.finance_table.item(row, 5).text()
        project = self.finance_table.item(row, 2).text()
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить финансовую запись?\nПроект: {project}\nСумма: {amount}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.execute("DELETE FROM finances WHERE id = ?", (finance_id,))
                self.load_finances()
                self.update_dashboard()
                self.statusBar().showMessage("Запись удалена", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить запись:\n{str(e)}")
    
    def create_contractors_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        toolbar = QHBoxLayout()
        
        add_btn = QPushButton("➕ Добавить подрядчика")
        add_btn.setObjectName("success")
        add_btn.clicked.connect(self.add_contractor)
        
        delete_btn = QPushButton("🗑️ Удалить выбранного")
        delete_btn.setObjectName("danger")
        delete_btn.clicked.connect(self.delete_contractor)
        
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.setObjectName("primary")
        refresh_btn.clicked.connect(self.load_contractors)
        
        toolbar.addWidget(add_btn)
        toolbar.addWidget(delete_btn)
        toolbar.addWidget(refresh_btn)
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        self.contractors_table = QTableWidget()
        self.setup_table(self.contractors_table,
                        ["ID", "ФИО", "Тип", "Специализация", "Рейтинг", "Ценовая категория"],
                        stretch_column=5)
        self.contractors_table.doubleClicked.connect(self.edit_contractor)
        
        layout.addWidget(self.contractors_table)
        self.load_contractors()
        
        return widget
    
    def load_contractors(self):
        contractors = self.db.fetchall("SELECT * FROM contractors")
        self.contractors_table.setRowCount(len(contractors))
        for i, contr in enumerate(contractors):
            for j in range(6):
                value = contr[j]
                if j == 2:
                    value = self.translate_contractor_type(value)
                elif j == 5:
                    value = self.translate_price_category(value)
                
                self.contractors_table.setItem(i, j, QTableWidgetItem(str(value)))
        
        self.contractors_table.resizeColumnsToContents()
        self.contractors_table.setColumnWidth(0, 60)
    
    def translate_contractor_type(self, type_):
        return type_ if type_ else "Не указан"
    
    def translate_price_category(self, cat):
        cats = {
            'economy': 'Эконом',
            'standard': 'Стандарт',
            'premium': 'Премиум'
        }
        return cats.get(cat, cat)
    
    def add_contractor(self):
        dialog = ContractorDialog(self.db, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_contractors()
    
    def edit_contractor(self, index):
        row = index.row()
        contractor_id = int(self.contractors_table.item(row, 0).text())
        dialog = ContractorDialog(self.db, self, contractor_id)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_contractors()
    
    def delete_contractor(self):
        selected = self.contractors_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите подрядчика для удаления")
            return
        
        row = selected[0].row()
        contractor_id = int(self.contractors_table.item(row, 0).text())
        contractor_name = self.contractors_table.item(row, 1).text()
        
        tasks_count = self.db.fetchone(
            "SELECT COUNT(*) FROM tasks WHERE contractor_id = ?", (contractor_id,)
        )[0]
        
        if tasks_count > 0:
            reply = QMessageBox.question(
                self, "Подтверждение",
                f"У подрядчика '{contractor_name}' есть {tasks_count} задач(и).\n"
                f"В задачах подрядчик будет заменён на 'Не назначен'.\n"
                f"Продолжить удаление?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
        else:
            reply = QMessageBox.question(
                self, "Подтверждение",
                f"Удалить подрядчика '{contractor_name}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.execute(
                    "UPDATE tasks SET contractor_id = NULL WHERE contractor_id = ?",
                    (contractor_id,)
                )
                self.db.execute("DELETE FROM contractors WHERE id = ?", (contractor_id,))
                
                self.load_contractors()
                self.statusBar().showMessage(f"Подрядчик '{contractor_name}' удалён", 3000)
                
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить подрядчика:\n{str(e)}")
    
    def create_tasks_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        toolbar = QHBoxLayout()
        
        add_btn = QPushButton("➕ Новая задача")
        add_btn.setObjectName("success")
        add_btn.clicked.connect(self.add_task)
        
        delete_btn = QPushButton("🗑️ Удалить выбранную")
        delete_btn.setObjectName("danger")
        delete_btn.clicked.connect(self.delete_task)
        
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.setObjectName("primary")
        refresh_btn.clicked.connect(self.load_tasks)
        
        toolbar.addWidget(add_btn)
        toolbar.addWidget(delete_btn)
        toolbar.addWidget(refresh_btn)
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        self.tasks_table = QTableWidget()
        self.setup_table(self.tasks_table,
                        ["ID", "Проект", "Задача", "Подрядчик", "Начало", "Окончание", "Статус", "Приоритет"],
                        stretch_column=7)
        self.tasks_table.doubleClicked.connect(self.edit_task)
        
        layout.addWidget(self.tasks_table)
        self.load_tasks()
        
        return widget
    
    def load_tasks(self):
        tasks = self.db.fetchall("""
            SELECT t.id, p.name, t.title, c.name, t.start_date, t.end_date, t.status, t.priority
            FROM tasks t
            LEFT JOIN projects p ON t.project_id = p.id
            LEFT JOIN contractors c ON t.contractor_id = c.id
            ORDER BY t.end_date
        """)
        
        self.tasks_table.setRowCount(len(tasks))
        for i, task in enumerate(tasks):
            for j in range(8):
                value = task[j]
                if j == 6:
                    value = self.translate_task_status(value)
                elif j == 7:
                    value = "🔴 Высокий" if value == 1 else "🟡 Средний" if value == 2 else "🟢 Низкий"
                
                item = QTableWidgetItem(str(value))
                if task[6] == 'delayed':
                    item.setBackground(QColor('#ffebee'))
                self.tasks_table.setItem(i, j, item)
        
        self.tasks_table.resizeColumnsToContents()
        self.tasks_table.setColumnWidth(0, 60)
    
    def translate_task_status(self, status):
        statuses = {
            'pending': 'Ожидает',
            'in_progress': 'В работе',
            'completed': 'Завершена',
            'delayed': 'Просрочена'
        }
        return statuses.get(status, status)
    
    def add_task(self):
        dialog = TaskDialog(self.db, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_tasks()
            self.update_dashboard()
    
    def edit_task(self, index):
        row = index.row()
        task_id = int(self.tasks_table.item(row, 0).text())
        dialog = TaskDialog(self.db, self, task_id)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_tasks()
            self.update_dashboard()
    
    def delete_task(self):
        selected = self.tasks_table.selectedItems()
        if not selected:
            QMessageBox.warning(self, "Внимание", "Выберите задачу для удаления")
            return
        
        row = selected[0].row()
        task_id = int(self.tasks_table.item(row, 0).text())
        task_name = self.tasks_table.item(row, 2).text()
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить задачу '{task_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
                self.load_tasks()
                self.update_dashboard()
                self.statusBar().showMessage(f"Задача '{task_name}' удалена", 3000)
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить задачу:\n{str(e)}")


class ClientDialog(QDialog):
    def __init__(self, db, parent=None, client_id=None):
        super().__init__(parent)
        self.db = db
        self.client_id = client_id
        self.setWindowTitle("Редактирование клиента" if client_id else "Новый клиент")
        self.setMinimumWidth(400)
        
        layout = QFormLayout(self)
        
        self.name_input = QLineEdit()
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Компания", "Физическое лицо"])
        self.phone_input = QLineEdit()
        self.email_input = QLineEdit()
        self.address_input = QTextEdit()
        self.inn_input = QLineEdit()
        self.contact_input = QLineEdit()
        
        layout.addRow("Название/ФИО:", self.name_input)
        layout.addRow("Тип:", self.type_combo)
        layout.addRow("Телефон:", self.phone_input)
        layout.addRow("Email:", self.email_input)
        layout.addRow("Адрес:", self.address_input)
        layout.addRow("ИНН:", self.inn_input)
        layout.addRow("Контактное лицо:", self.contact_input)
        
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        if client_id:
            self.load_client()
    
    def load_client(self):
        client = self.db.fetchone("SELECT * FROM clients WHERE id = ?", (self.client_id,))
        if client:
            self.name_input.setText(client[1])
            self.type_combo.setCurrentIndex(0 if client[2] == 'company' else 1)
            self.phone_input.setText(client[3] or "")
            self.email_input.setText(client[4] or "")
            self.address_input.setText(client[5] or "")
            self.inn_input.setText(client[6] or "")
            self.contact_input.setText(client[7] or "")
    
    def save(self):
        name = self.name_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Невозможно сохранить", "Название/ФИО клиента не может быть пустым")
            return
        
        type_ = 'company' if self.type_combo.currentIndex() == 0 else 'individual'
        data = (
            name,
            type_,
            self.phone_input.text().strip(),
            self.email_input.text().strip(),
            self.address_input.toPlainText().strip(),
            self.inn_input.text().strip(),
            self.contact_input.text().strip()
        )
        
        try:
            if self.client_id:
                self.db.execute("""
                    UPDATE clients SET name=?, type=?, phone=?, email=?, address=?, inn=?, contact_person=?
                    WHERE id=?
                """, (*data, self.client_id))
            else:
                self.db.execute("""
                    INSERT INTO clients (name, type, phone, email, address, inn, contact_person)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, data)
            
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{str(e)}")


class ProjectDialog(QDialog):
    def __init__(self, db, parent=None, project_id=None):
        super().__init__(parent)
        self.db = db
        self.project_id = project_id
        self.setWindowTitle("Редактирование проекта" if project_id else "Новый проект")
        self.setMinimumWidth(450)
        
        layout = QFormLayout(self)
        
        self.name_input = QLineEdit()
        
        self.client_combo = QComboBox()
        clients = db.fetchall("SELECT id, name FROM clients")
        for cid, name in clients:
            self.client_combo.addItem(name, cid)
        
        self.address_input = QTextEdit()
        
        self.status_combo = QComboBox()
        self.status_combo.addItems(["Планирование", "Активен", "Приостановлен", "Завершён", "Отменён"])
        
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate())
        
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate().addMonths(6))
        
        self.budget_input = QLineEdit()
        self.budget_input.setPlaceholderText("0.00")
        
        self.desc_input = QTextEdit()
        
        layout.addRow("Название:", self.name_input)
        layout.addRow("Клиент:", self.client_combo)
        layout.addRow("Адрес объекта:", self.address_input)
        layout.addRow("Статус:", self.status_combo)
        layout.addRow("Дата начала:", self.start_date)
        layout.addRow("Дата окончания:", self.end_date)
        layout.addRow("Бюджет (₽):", self.budget_input)
        layout.addRow("Описание:", self.desc_input)
        
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        if project_id:
            self.load_project()
    
    def load_project(self):
        project = self.db.fetchone("SELECT * FROM projects WHERE id = ?", (self.project_id,))
        if project:
            self.name_input.setText(project[1])
            index = self.client_combo.findData(project[2])
            if index >= 0:
                self.client_combo.setCurrentIndex(index)
            self.address_input.setText(project[3] or "")
            
            status_map = {'planning': 0, 'active': 1, 'paused': 2, 'completed': 3, 'cancelled': 4}
            self.status_combo.setCurrentIndex(status_map.get(project[4], 0))
            
            if project[5]:
                self.start_date.setDate(QDate.fromString(project[5], "yyyy-MM-dd"))
            if project[6]:
                self.end_date.setDate(QDate.fromString(project[6], "yyyy-MM-dd"))
            
            self.budget_input.setText(str(project[7] or ""))
            self.desc_input.setText(project[9] or "")
    
    def save(self):
        name = self.name_input.text().strip()
        
        if not name:
            QMessageBox.warning(self, "Невозможно сохранить", "Название проекта не может быть пустым")
            return
        
        if self.client_combo.currentData() is None:
            QMessageBox.warning(self, "Невозможно сохранить", "Выберите клиента для проекта")
            return
        
        try:
            budget = float(self.budget_input.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "Невозможно сохранить", "Бюджет должен быть числом")
            return
        
        status_map = ['planning', 'active', 'paused', 'completed', 'cancelled']
        
        data = (
            name,
            self.client_combo.currentData(),
            self.address_input.toPlainText().strip(),
            status_map[self.status_combo.currentIndex()],
            self.start_date.date().toString("yyyy-MM-dd"),
            self.end_date.date().toString("yyyy-MM-dd"),
            budget,
            self.desc_input.toPlainText().strip()
        )
        
        try:
            if self.project_id:
                self.db.execute("""
                    UPDATE projects SET name=?, client_id=?, address=?, status=?, 
                    start_date=?, end_date=?, total_budget=?, description=?
                    WHERE id=?
                """, (*data, self.project_id))
            else:
                self.db.execute("""
                    INSERT INTO projects (name, client_id, address, status, start_date, end_date, total_budget, description)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, data)
            
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{str(e)}")


class FinanceDialog(QDialog):
    def __init__(self, db, parent=None, type_='income', finance_id=None):
        super().__init__(parent)
        self.db = db
        self.type_ = type_
        self.finance_id = finance_id
        self.setWindowTitle("Редактирование дохода" if (finance_id and type_ == 'income') else 
                          "Редактирование расхода" if finance_id else
                          "Новый доход" if type_ == 'income' else "Новый расход")
        self.setMinimumWidth(400)
        
        layout = QFormLayout(self)
        
        self.project_combo = QComboBox()
        projects = db.fetchall("SELECT id, name FROM projects")
        self.project_combo.addItem("Общий", None)
        for pid, name in projects:
            self.project_combo.addItem(name, pid)
        
        self.category_combo = QComboBox()
        if type_ == 'income':
            self.category_combo.addItems(["Аванс", "Оплата по этапам", "Финальный расчёт", "Доп. услуги"])
        else:
            self.category_combo.addItems(["Материалы", "Зарплата", "Аренда техники", "Субподряд", "Налоги", "Прочее"])
        
        self.amount_input = QLineEdit()
        self.amount_input.setPlaceholderText("0.00")
        
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())
        
        self.status_combo = QComboBox()
        self.status_combo.addItems(["Запланировано", "Выполнено", "Отменено"])
        
        self.desc_input = QTextEdit()
        
        layout.addRow("Проект:", self.project_combo)
        layout.addRow("Категория:", self.category_combo)
        layout.addRow("Сумма (₽):", self.amount_input)
        layout.addRow("Дата:", self.date_input)
        layout.addRow("Статус:", self.status_combo)
        layout.addRow("Описание:", self.desc_input)
        
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        if finance_id:
            self.load_finance()
    
    def load_finance(self):
        finance = self.db.fetchone("SELECT * FROM finances WHERE id = ?", (self.finance_id,))
        if finance:
            index = self.project_combo.findData(finance[1])
            if index >= 0:
                self.project_combo.setCurrentIndex(index)
            
            categories = [self.category_combo.itemText(i) for i in range(self.category_combo.count())]
            if finance[3] in categories:
                self.category_combo.setCurrentIndex(categories.index(finance[3]))
            
            self.amount_input.setText(str(finance[4]))
            self.date_input.setDate(QDate.fromString(finance[5], "yyyy-MM-dd"))
            
            status_map = {'planned': 0, 'completed': 1, 'cancelled': 2}
            self.status_combo.setCurrentIndex(status_map.get(finance[7], 0))
            self.desc_input.setText(finance[6] or "")
    
    def save(self):
        try:
            amount = float(self.amount_input.text())
            if amount <= 0:
                QMessageBox.warning(self, "Невозможно сохранить", "Сумма должна быть больше 0")
                return
        except ValueError:
            QMessageBox.warning(self, "Невозможно сохранить", "Введите корректную сумму")
            return
        
        status_map = ['planned', 'completed', 'cancelled']
        
        data = (
            self.project_combo.currentData(),
            self.type_,
            self.category_combo.currentText(),
            amount,
            self.date_input.date().toString("yyyy-MM-dd"),
            self.desc_input.toPlainText().strip(),
            status_map[self.status_combo.currentIndex()]
        )
        
        try:
            if self.finance_id:
                self.db.execute("""
                    UPDATE finances SET project_id=?, type=?, category=?, amount=?, date=?, description=?, status=?
                    WHERE id=?
                """, (*data, self.finance_id))
            else:
                self.db.execute("""
                    INSERT INTO finances (project_id, type, category, amount, date, description, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, data)
            
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{str(e)}")


class ContractorDialog(QDialog):
    def __init__(self, db, parent=None, contractor_id=None):
        super().__init__(parent)
        self.db = db
        self.contractor_id = contractor_id
        self.setWindowTitle("Редактирование подрядчика" if contractor_id else "Новый подрядчик")
        self.setMinimumWidth(450)
        
        layout = QFormLayout(self)
        
        # ФИО
        self.name_input = QLineEdit()
        layout.addRow("ФИО:", self.name_input)
        
        # Тип с кнопками добавления и удаления
        type_widget = QWidget()
        type_layout = QHBoxLayout(type_widget)
        type_layout.setContentsMargins(0, 0, 0, 0)
        type_layout.setSpacing(5)
        
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Поставщик", "Бригада", "Проектировщик"])
        self.type_combo.setMinimumWidth(200)
        
        # Кнопка добавления типа
        add_type_btn = QPushButton()
        add_type_btn.setText("\u002B")  # Плюс
        add_type_btn.setFixedSize(32, 32)
        add_type_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-weight: bold;
                border-radius: 16px;
                font-size: 20px;
                border: 2px solid #1e8449;
                padding-bottom: 2px;
            }
            QPushButton:hover {
                background-color: #219a52;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
        """)
        add_type_btn.setToolTip("Добавить новый тип")
        add_type_btn.clicked.connect(self.add_custom_type)
        
        # Кнопка удаления типа
        del_type_btn = QPushButton()
        del_type_btn.setText("\u2212")  # Минус
        del_type_btn.setFixedSize(32, 32)
        del_type_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                font-weight: bold;
                border-radius: 16px;
                font-size: 20px;
                border: 2px solid #c0392b;
                padding-bottom: 2px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
            QPushButton:pressed {
                background-color: #a93226;
            }
        """)
        del_type_btn.setToolTip("Удалить выбранный тип")
        del_type_btn.clicked.connect(self.delete_custom_type)
        
        type_layout.addWidget(self.type_combo, stretch=1)
        type_layout.addWidget(add_type_btn)
        type_layout.addWidget(del_type_btn)
        
        layout.addRow("Тип:", type_widget)
        
        # Остальные поля
        self.spec_input = QLineEdit()
        layout.addRow("Специализация:", self.spec_input)
        
        self.phone_input = QLineEdit()
        layout.addRow("Телефон:", self.phone_input)
        
        self.email_input = QLineEdit()
        layout.addRow("Email:", self.email_input)
        
        self.rating_combo = QComboBox()
        self.rating_combo.addItems(["1", "2", "3", "4", "5"])
        self.rating_combo.setCurrentIndex(2)
        layout.addRow("Рейтинг:", self.rating_combo)
        
        self.price_combo = QComboBox()
        self.price_combo.addItems(["Эконом", "Стандарт", "Премиум"])
        self.price_combo.setCurrentIndex(1)
        layout.addRow("Ценовая категория:", self.price_combo)
        
        # Кнопки
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        if contractor_id:
            self.load_contractor()
    
    def add_custom_type(self):
        """Добавление нового типа подрядчика"""
        text, ok = QInputDialog.getText(self, "Новый тип", "Введите название типа подрядчика:")
        
        if ok and text.strip():
            clean_text = text.strip()
            if self.type_combo.findText(clean_text) == -1:
                self.type_combo.addItem(clean_text)
                self.type_combo.setCurrentIndex(self.type_combo.count() - 1)
            else:
                self.type_combo.setCurrentText(clean_text)
                QMessageBox.information(self, "Информация", f"Тип '{clean_text}' уже существует")
    
    def delete_custom_type(self):
        """Удаление выбранного типа подрядчика"""
        current_type = self.type_combo.currentText()
        current_index = self.type_combo.currentIndex()
        
        # Защита от удаления стандартных типов
        default_types = ["Поставщик", "Бригада", "Проектировщик"]
        
        if current_type in default_types:
            QMessageBox.warning(
                self,
                "Нельзя удалить",
                f"Тип '{current_type}' является стандартным и не может быть удалён.\n\n"
                f"Вы можете удалить только пользовательские типы."
            )
            return
        
        # Проверяем, используется ли тип в базе данных
        count = self.db.fetchone(
            "SELECT COUNT(*) FROM contractors WHERE type = ?", (current_type,)
        )[0]
        
        if count > 0:
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Тип '{current_type}' используется у {count} подрядчик(ов).\n\n"
                f"При удалении типа у этих подрядчиков тип станет пустым.\n\n"
                f"Удалить тип '{current_type}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
        else:
            reply = QMessageBox.question(
                self,
                "Подтверждение удаления",
                f"Удалить тип '{current_type}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Удаляем из комбобокса
            self.type_combo.removeItem(current_index)
            
            # Устанавливаем первый тип по умолчанию
            if self.type_combo.count() > 0:
                self.type_combo.setCurrentIndex(0)
            
            QMessageBox.information(self, "Успешно", f"Тип '{current_type}' удалён")
    
    def load_contractor(self):
        contractor = self.db.fetchone("SELECT * FROM contractors WHERE id = ?", (self.contractor_id,))
        if contractor:
            self.name_input.setText(contractor[1])
            
            # Добавляем тип в список если его нет
            contractor_type = contractor[2] if contractor[2] else ""
            index = self.type_combo.findText(contractor_type)
            if index >= 0:
                self.type_combo.setCurrentIndex(index)
            elif contractor_type:
                self.type_combo.addItem(contractor_type)
                self.type_combo.setCurrentIndex(self.type_combo.count() - 1)
            
            self.spec_input.setText(contractor[3] or "")
            self.phone_input.setText(contractor[4] or "")
            self.email_input.setText(contractor[5] or "")
            self.rating_combo.setCurrentIndex((contractor[6] or 3) - 1)
            
            price_map = {'economy': 0, 'standard': 1, 'premium': 2}
            self.price_combo.setCurrentIndex(price_map.get(contractor[7], 1))
    
    def save(self):
        # Валидация
        name = self.name_input.text().strip()
        type_ = self.type_combo.currentText().strip()
        
        errors = []
        
        if not name:
            errors.append("• ФИО не может быть пустым")
        
        if not type_:
            errors.append("• Тип подрядчика не выбран")
        
        if errors:
            QMessageBox.warning(
                self,
                "Невозможно сохранить",
                "Пожалуйста, исправьте следующие ошибки:\n\n" + "\n".join(errors)
            )
            return
        
        price_map = ['economy', 'standard', 'premium']
        
        data = (
            name,
            type_,
            self.spec_input.text().strip(),
            self.phone_input.text().strip(),
            self.email_input.text().strip(),
            int(self.rating_combo.currentText()),
            price_map[self.price_combo.currentIndex()]
        )
        
        try:
            if self.contractor_id:
                self.db.execute("""
                    UPDATE contractors SET name=?, type=?, specialization=?, phone=?, email=?, rating=?, price_category=?
                    WHERE id=?
                """, (*data, self.contractor_id))
            else:
                self.db.execute("""
                    INSERT INTO contractors (name, type, specialization, phone, email, rating, price_category)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, data)
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Ошибка базы данных",
                f"Не удалось сохранить подрядчика:\n\n{str(e)}"
            )


class TaskDialog(QDialog):
    def __init__(self, db, parent=None, task_id=None):
        super().__init__(parent)
        self.db = db
        self.task_id = task_id
        self.setWindowTitle("Редактирование задачи" if task_id else "Новая задача")
        self.setMinimumWidth(450)
        
        layout = QFormLayout(self)
        
        self.project_combo = QComboBox()
        projects = db.fetchall("SELECT id, name FROM projects WHERE status IN ('planning', 'active')")
        for pid, name in projects:
            self.project_combo.addItem(name, pid)
        
        self.title_input = QLineEdit()
        self.desc_input = QTextEdit()
        
        self.contractor_combo = QComboBox()
        contractors = db.fetchall("SELECT id, name FROM contractors")
        self.contractor_combo.addItem("Не назначен", None)
        for cid, name in contractors:
            self.contractor_combo.addItem(name, cid)
        
        self.start_date = QDateEdit()
        self.start_date.setCalendarPopup(True)
        self.start_date.setDate(QDate.currentDate())
        
        self.end_date = QDateEdit()
        self.end_date.setCalendarPopup(True)
        self.end_date.setDate(QDate.currentDate().addDays(7))
        
        self.status_combo = QComboBox()
        self.status_combo.addItems(["Ожидает", "В работе", "Завершена", "Просрочена"])
        
        self.priority_combo = QComboBox()
        self.priority_combo.addItems(["Высокий", "Средний", "Низкий"])
        self.priority_combo.setCurrentIndex(1)
        
        self.budget_input = QLineEdit()
        self.budget_input.setPlaceholderText("0.00")
        
        layout.addRow("Проект:", self.project_combo)
        layout.addRow("Название задачи:", self.title_input)
        layout.addRow("Описание:", self.desc_input)
        layout.addRow("Подрядчик:", self.contractor_combo)
        layout.addRow("Дата начала:", self.start_date)
        layout.addRow("Дата окончания:", self.end_date)
        layout.addRow("Статус:", self.status_combo)
        layout.addRow("Приоритет:", self.priority_combo)
        layout.addRow("Бюджет (₽):", self.budget_input)
        
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        if task_id:
            self.load_task()
    
    def load_task(self):
        task = self.db.fetchone("SELECT * FROM tasks WHERE id = ?", (self.task_id,))
        if task:
            index = self.project_combo.findData(task[1])
            if index >= 0:
                self.project_combo.setCurrentIndex(index)
            
            self.title_input.setText(task[2])
            self.desc_input.setText(task[3] or "")
            
            index = self.contractor_combo.findData(task[4])
            if index >= 0:
                self.contractor_combo.setCurrentIndex(index)
            
            if task[5]:
                self.start_date.setDate(QDate.fromString(task[5], "yyyy-MM-dd"))
            if task[6]:
                self.end_date.setDate(QDate.fromString(task[6], "yyyy-MM-dd"))
            
            status_map = {'pending': 0, 'in_progress': 1, 'completed': 2, 'delayed': 3}
            self.status_combo.setCurrentIndex(status_map.get(task[7], 0))
            
            priority_map = {1: 0, 2: 1, 3: 2}
            self.priority_combo.setCurrentIndex(priority_map.get(task[8], 1))
            
            self.budget_input.setText(str(task[9] or ""))
    
    def save(self):
        title = self.title_input.text().strip()
        
        if not title:
            QMessageBox.warning(self, "Невозможно сохранить", "Название задачи не может быть пустым")
            return
        
        if self.project_combo.currentData() is None:
            QMessageBox.warning(self, "Невозможно сохранить", "Выберите проект для задачи")
            return
        
        try:
            budget = float(self.budget_input.text() or 0)
        except ValueError:
            QMessageBox.warning(self, "Невозможно сохранить", "Бюджет должен быть числом")
            return
        
        status_map = ['pending', 'in_progress', 'completed', 'delayed']
        priority_map = [1, 2, 3]
        
        data = (
            self.project_combo.currentData(),
            title,
            self.desc_input.toPlainText().strip(),
            self.contractor_combo.currentData(),
            self.start_date.date().toString("yyyy-MM-dd"),
            self.end_date.date().toString("yyyy-MM-dd"),
            status_map[self.status_combo.currentIndex()],
            priority_map[self.priority_combo.currentIndex()],
            budget
        )
        
        try:
            if self.task_id:
                self.db.execute("""
                    UPDATE tasks SET project_id=?, title=?, description=?, contractor_id=?, 
                    start_date=?, end_date=?, status=?, priority=?, budget_allocated=?
                    WHERE id=?
                """, (*data, self.task_id))
            else:
                self.db.execute("""
                    INSERT INTO tasks (project_id, title, description, contractor_id, start_date, end_date, status, priority, budget_allocated)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, data)
            
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())