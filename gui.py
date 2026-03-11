"""
Log File Analyzer GUI - Main Application using PySide6
Professional DevOps-grade log analysis tool with visualization
"""

import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Tuple

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QFileDialog, QTabWidget,
    QTableWidget, QTableWidgetItem, QMessageBox, QProgressBar,
    QComboBox, QSplitter, QStatusBar, QHeaderView, QDialog, QTextEdit
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSize, QEvent
from PySide6.QtGui import QIcon, QColor, QFont, QPixmap, QAction, QKeySequence

# Import matplotlib after PySide6 to avoid conflicts
import matplotlib
matplotlib.use('Qt5Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np

from analyzer import LogAnalyzer


class AnalysisWorker(QThread):
    """Worker thread for log analysis to keep UI responsive."""
    
    progress = Signal(int)
    finished = Signal(dict)
    error = Signal(str)
    
    def __init__(self, log_file: str):
        super().__init__()
        self.log_file = log_file
        self.analyzer = None
    
    def run(self):
        """Run the analysis in a separate thread."""
        try:
            self.analyzer = LogAnalyzer(self.log_file)
            self.progress.emit(25)
            
            self.analyzer.read_logs()
            self.progress.emit(50)
            
            if not self.analyzer.logs:
                self.error.emit("No logs found in file")
                return
            
            self.analyzer.parse_logs()
            self.progress.emit(75)
            
            # Prepare analysis data
            counts = self.analyzer.count_errors_warnings()
            top_errors = self.analyzer.get_most_frequent_error(10)
            top_warnings = self.analyzer.get_most_frequent_warning(10)
            patterns = self.analyzer.get_error_patterns()
            
            result = {
                'counts': counts,
                'top_errors': top_errors,
                'top_warnings': top_warnings,
                'patterns': patterns,
                'analyzer': self.analyzer,
                'file': self.log_file
            }
            
            self.progress.emit(100)
            self.finished.emit(result)
            
        except Exception as e:
            self.error.emit(f"Analysis failed: {str(e)}")


class MatplotlibCanvas(FigureCanvas):
    """Matplotlib canvas for embedding charts in PySide6."""
    
    def __init__(self, parent=None, width=10, height=6, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor='#f5f5f5')
        self.axes = self.fig.add_subplot(111)
        self.fig.patch.set_facecolor('#ffffff')
        
        super().__init__(self.fig)
        self.setParent(parent)
    
    def plot_error_frequency(self, errors: List[Tuple[str, int]]):
        """Plot error frequency bar chart."""
        self.axes.clear()
        
        if not errors:
            self.axes.text(0.5, 0.5, 'No errors to display',
                          ha='center', va='center', fontsize=14)
            self.draw()
            return
        
        messages, counts = zip(*errors[:10])
        colors = ['#e74c3c' if count > 3 else '#f39c12' if count > 1 else '#3498db' 
                 for count in counts]
        
        self.axes.barh(range(len(messages)), counts, color=colors)
        self.axes.set_yticks(range(len(messages)))
        self.axes.set_yticklabels([msg[:40] + '...' if len(msg) > 40 else msg 
                                   for msg in messages], fontsize=9)
        self.axes.set_xlabel('Frequency', fontsize=11, fontweight='bold')
        self.axes.set_title('Top 10 Most Frequent Errors', fontsize=12, fontweight='bold')
        self.axes.grid(axis='x', alpha=0.3)
        self.axes.invert_yaxis()
        
        for i, count in enumerate(counts):
            self.axes.text(count + 0.1, i, str(count), va='center', fontweight='bold')
        
        self.fig.tight_layout()
        self.draw()
    
    def plot_log_level_distribution(self, counts: Dict[str, int]):
        """Plot pie chart of log level distribution."""
        self.axes.clear()
        
        levels = ['ERRORS', 'WARNINGS', 'INFO', 'UNKNOWN']
        values = [counts.get(level, 0) for level in levels]
        colors_pie = ['#e74c3c', '#f39c12', '#2ecc71', '#95a5a6']
        
        # Filter out zero values
        non_zero = [(level, value, color) for level, value, color in 
                   zip(levels, values, colors_pie) if value > 0]
        
        if non_zero:
            labels, data, colors_filtered = zip(*non_zero)
            wedges, texts, autotexts = self.axes.pie(data, labels=labels, autopct='%1.1f%%',
                                                      colors=colors_filtered, startangle=90)
            
            for autotext in autotexts:
                autotext.set_color('white')
                autotext.set_fontweight('bold')
                autotext.set_fontsize(10)
            
            for text in texts:
                text.set_fontsize(10)
                text.set_fontweight('bold')
        
        self.axes.set_title('Log Level Distribution', fontsize=12, fontweight='bold')
        self.fig.tight_layout()
        self.draw()
    
    def plot_error_patterns(self, patterns: Dict[str, int]):
        """Plot error patterns chart."""
        self.axes.clear()
        
        if not patterns:
            self.axes.text(0.5, 0.5, 'No patterns detected',
                          ha='center', va='center', fontsize=14)
            self.draw()
            return
        
        # Sort by count and get top 8
        sorted_patterns = sorted(patterns.items(), key=lambda x: x[1], reverse=True)[:8]
        pattern_names, counts = zip(*sorted_patterns)
        
        colors = plt.cm.Set3(range(len(pattern_names)))
        bars = self.axes.bar(range(len(pattern_names)), counts, color=colors, edgecolor='black', linewidth=1.5)
        
        self.axes.set_xticks(range(len(pattern_names)))
        self.axes.set_xticklabels(pattern_names, rotation=45, ha='right', fontsize=9)
        self.axes.set_ylabel('Count', fontsize=11, fontweight='bold')
        self.axes.set_title('Error Pattern Categories', fontsize=12, fontweight='bold')
        self.axes.grid(axis='y', alpha=0.3)
        
        for bar, count in zip(bars, counts):
            height = bar.get_height()
            self.axes.text(bar.get_x() + bar.get_width()/2., height,
                          f'{int(count)}', ha='center', va='bottom', fontweight='bold')
        
        self.fig.tight_layout()
        self.draw()


class LogFileAnalyzerGUI(QMainWindow):
    """Main GUI application for Log File Analyzer."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Log File Analyzer - Professional DevOps Tool")
        self.setGeometry(100, 100, 1600, 900)
        
        # Set application style
        self.setStyleSheet(self._get_stylesheet())
        
        self.current_log_file = None
        self.analyzer = None
        self.logs_df = None
        self.analysis_data = None
        
        self.init_ui()
        self.setup_menu()
    
    def _get_stylesheet(self) -> str:
        """Define application stylesheet."""
        return """
        QMainWindow {
            background-color: #f5f5f5;
        }
        QTabWidget::pane {
            border: 1px solid #ddd;
        }
        QTabBar::tab {
            background-color: #ecf0f1;
            border: 1px solid #ddd;
            padding: 5px 15px;
            margin-right: 2px;
        }
        QTabBar::tab:selected {
            background-color: #3498db;
            color: white;
            font-weight: bold;
        }
        QPushButton {
            background-color: #3498db;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #2980b9;
        }
        QPushButton:pressed {
            background-color: #1f618d;
        }
        QLineEdit, QComboBox {
            padding: 8px;
            border: 1px solid #bdc3c7;
            border-radius: 4px;
            background-color: white;
        }
        QLabel {
            color: #2c3e50;
            font-weight: 500;
        }
        QTableWidget {
            border: 1px solid #ddd;
            gridline-color: #ecf0f1;
            background-color: white;
        }
        QHeaderView::section {
            background-color: #34495e;
            color: white;
            padding: 5px;
            border: 1px solid #2c3e50;
            font-weight: bold;
        }
        QProgressBar {
            border: 1px solid #bdc3c7;
            border-radius: 4px;
            text-align: center;
            background-color: white;
        }
        QProgressBar::chunk {
            background-color: #2ecc71;
        }
        QMessageBox {
            background-color: #f5f5f5;
        }
        """
    
    def init_ui(self):
        """Initialize the user interface."""
        # Central widget and main layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Top panel - File selection
        top_panel = self._create_top_panel()
        main_layout.addWidget(top_panel)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(100)
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumHeight(20)
        main_layout.addWidget(self.progress_bar)
        
        # Tabs for different views
        tabs = QTabWidget()
        
        # Tab 1: Dashboard
        self.dashboard_tab = self._create_dashboard_tab()
        tabs.addTab(self.dashboard_tab, "📊 Dashboard")
        
        # Tab 2: Log Table
        self.table_tab = self._create_table_tab()
        tabs.addTab(self.table_tab, "📋 Log Viewer")
        
        # Tab 3: Search & Filter
        self.search_tab = self._create_search_tab()
        tabs.addTab(self.search_tab, "🔎 Search")
        
        # Tab 4: Error Detection
        self.error_tab = self._create_error_tab()
        tabs.addTab(self.error_tab, "🧠 Error Detection")
        
        # Tab 5: Statistics
        self.stats_tab = self._create_stats_tab()
        tabs.addTab(self.stats_tab, "📈 Statistics")
        
        main_layout.addWidget(tabs)
        
        # Status bar
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("Ready | No file loaded")
    
    def _create_top_panel(self) -> QWidget:
        """Create the top panel with file selection."""
        panel = QWidget()
        layout = QHBoxLayout(panel)
        
        # File selector button
        self.open_btn = QPushButton("📂 Open Log File")
        self.open_btn.setMinimumHeight(40)
        self.open_btn.clicked.connect(self.open_file)
        layout.addWidget(self.open_btn)
        
        # File path display
        self.file_label = QLabel("No file selected")
        self.file_label.setStyleSheet("color: #7f8c8d; font-style: italic;")
        layout.addWidget(self.file_label)
        
        # Clear button
        self.clear_btn = QPushButton("🗑️ Clear")
        self.clear_btn.clicked.connect(self.clear_analysis)
        layout.addWidget(self.clear_btn)
        
        # Export button
        self.export_btn = QPushButton("💾 Export Report")
        self.export_btn.clicked.connect(self.export_analysis)
        layout.addWidget(self.export_btn)
        
        layout.addStretch()
        return panel
    
    def _create_dashboard_tab(self) -> QWidget:
        """Create the dashboard tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Statistics grid
        stats_panel = self._create_stats_panel()
        layout.addWidget(stats_panel)
        
        # Charts
        splitter = QSplitter(Qt.Horizontal)
        
        # Error frequency chart
        self.error_chart_canvas = MatplotlibCanvas(width=8, height=5)
        chart_widget1 = QWidget()
        chart_layout1 = QVBoxLayout(chart_widget1)
        chart_layout1.addWidget(QLabel("Top Errors"))
        chart_layout1.addWidget(self.error_chart_canvas)
        splitter.addWidget(chart_widget1)
        
        # Pattern chart
        self.pattern_chart_canvas = MatplotlibCanvas(width=8, height=5)
        chart_widget2 = QWidget()
        chart_layout2 = QVBoxLayout(chart_widget2)
        chart_layout2.addWidget(QLabel("Error Patterns"))
        chart_layout2.addWidget(self.pattern_chart_canvas)
        splitter.addWidget(chart_widget2)
        
        layout.addWidget(splitter)
        return widget
    
    def _create_stats_panel(self) -> QWidget:
        """Create statistics summary panel."""
        panel = QWidget()
        layout = QHBoxLayout(panel)
        
        # Create stat boxes
        self.stat_total = self._create_stat_box("Total Logs", "0", "#3498db")
        self.stat_errors = self._create_stat_box("Errors", "0", "#e74c3c")
        self.stat_warnings = self._create_stat_box("Warnings", "0", "#f39c12")
        self.stat_info = self._create_stat_box("Info", "0", "#2ecc71")
        self.stat_health = self._create_stat_box("Health", "N/A", "#95a5a6")
        
        layout.addWidget(self.stat_total)
        layout.addWidget(self.stat_errors)
        layout.addWidget(self.stat_warnings)
        layout.addWidget(self.stat_info)
        layout.addWidget(self.stat_health)
        
        return panel
    
    def _create_stat_box(self, title: str, value: str, color: str) -> QWidget:
        """Create a single statistic box."""
        box = QWidget()
        layout = QVBoxLayout(box)
        
        title_label = QLabel(title)
        title_label.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 11px;")
        
        value_label = QLabel(value)
        value_label.setStyleSheet(f"color: {color}; font-size: 24px; font-weight: bold;")
        
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addStretch()
        
        box.setStyleSheet(f"""
            QWidget {{
                background-color: white;
                border: 2px solid {color};
                border-radius: 8px;
                padding: 15px;
            }}
        """)
        
        return box
    
    def _create_table_tab(self) -> QWidget:
        """Create the log table viewer tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Controls
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Filter:"))
        self.table_filter_combo = QComboBox()
        self.table_filter_combo.addItems(["All", "ERROR", "WARNING", "INFO", "DEBUG"])
        self.table_filter_combo.currentTextChanged.connect(self.update_log_table)
        controls.addWidget(self.table_filter_combo)
        controls.addStretch()
        
        layout.addLayout(controls)
        
        # Log table
        self.log_table = QTableWidget()
        self.log_table.setColumnCount(4)
        self.log_table.setHorizontalHeaderLabels(["Timestamp", "Level", "Message", "Details"])
        self.log_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.log_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.log_table.setStyleSheet("gridline-color: #ecf0f1;")
        
        layout.addWidget(self.log_table)
        return widget
    
    def _create_search_tab(self) -> QWidget:
        """Create the search and filter tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Search controls
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Search:"))
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search logs by keyword...")
        self.search_input.textChanged.connect(self.perform_search)
        search_layout.addWidget(self.search_input)
        
        search_layout.addWidget(QLabel("Log Level:"))
        self.search_level = QComboBox()
        self.search_level.addItems(["All", "ERROR", "WARNING", "INFO", "DEBUG"])
        self.search_level.currentTextChanged.connect(self.perform_search)
        search_layout.addWidget(self.search_level)
        
        layout.addLayout(search_layout)
        
        # Results count
        self.search_result_label = QLabel("Results: 0")
        self.search_result_label.setStyleSheet("color: #7f8c8d; font-weight: bold;")
        layout.addWidget(self.search_result_label)
        
        # Results table
        self.search_table = QTableWidget()
        self.search_table.setColumnCount(4)
        self.search_table.setHorizontalHeaderLabels(["Timestamp", "Level", "Message", "Index"])
        self.search_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        layout.addWidget(self.search_table)
        
        return widget
    
    def _create_error_tab(self) -> QWidget:
        """Create the error detection tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Error pattern analysis
        patterns_label = QLabel("Error Pattern Analysis")
        patterns_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        layout.addWidget(patterns_label)
        
        # Error patterns list
        self.error_patterns_table = QTableWidget()
        self.error_patterns_table.setColumnCount(3)
        self.error_patterns_table.setHorizontalHeaderLabels(["Pattern Type", "Count", "Percentage"])
        self.error_patterns_table.setMaximumHeight(250)
        layout.addWidget(self.error_patterns_table)
        
        # Top errors section
        top_errors_label = QLabel("Top Errors That Occurred")
        top_errors_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        layout.addWidget(top_errors_label)
        
        # Distribution chart
        self.distrib_chart_canvas = MatplotlibCanvas(width=10, height=4)
        layout.addWidget(self.distrib_chart_canvas)
        
        return widget
    
    def _create_stats_tab(self) -> QWidget:
        """Create the statistics tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Statistics display
        stats_label = QLabel("Log File Statistics")
        stats_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        layout.addWidget(stats_label)
        
        # Summary info
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setMaximumHeight(200)
        layout.addWidget(self.summary_text)
        
        # Distribution pie chart
        self.pie_chart_canvas = MatplotlibCanvas(width=10, height=5)
        layout.addWidget(self.pie_chart_canvas)
        
        return widget
    
    def setup_menu(self):
        """Setup application menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        open_action = QAction("Open Log File", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self.open_file)
        file_menu.addAction(open_action)
        
        export_action = QAction("Export Report", self)
        export_action.setShortcut(QKeySequence.Save)
        export_action.triggered.connect(self.export_analysis)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Tools menu
        tools_menu = menubar.addMenu("Tools")
        
        refresh_action = QAction("Refresh Analysis", self)
        refresh_action.setShortcut("F5")
        refresh_action.triggered.connect(self.refresh_analysis)
        tools_menu.addAction(refresh_action)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def open_file(self):
        """Open file dialog and load log file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Log File",
            "",
            "Log Files (*.log *.txt);;All Files (*)"
        )
        
        if file_path:
            self.current_log_file = file_path
            self.file_label.setText(f"📂 {Path(file_path).name}")
            self.analyze_file(file_path)
    
    def analyze_file(self, file_path: str):
        """Analyze the selected log file."""
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.open_btn.setEnabled(False)
        
        # Run analysis in separate thread
        self.worker = AnalysisWorker(file_path)
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.on_analysis_finished)
        self.worker.error.connect(self.on_analysis_error)
        self.worker.start()
    
    def update_progress(self, value: int):
        """Update progress bar."""
        self.progress_bar.setValue(value)
    
    def on_analysis_finished(self, result: dict):
        """Handle analysis completion."""
        self.analysis_data = result
        self.analyzer = result['analyzer']
        
        self.progress_bar.setVisible(False)
        self.open_btn.setEnabled(True)
        
        # Update all visualizations
        self.update_dashboard(result)
        self.update_log_table()
        self.update_error_tab(result)
        self.update_stats_tab(result)
        
        self.statusBar.showMessage(
            f"✓ Analysis complete | {result['counts']['TOTAL']} logs | "
            f"{result['counts']['ERRORS']} errors"
        )
    
    def on_analysis_error(self, error_msg: str):
        """Handle analysis error."""
        self.progress_bar.setVisible(False)
        self.open_btn.setEnabled(True)
        QMessageBox.critical(self, "Analysis Error", error_msg)
        self.statusBar.showMessage("❌ Analysis failed")
    
    def update_dashboard(self, result: dict):
        """Update dashboard with analysis results."""
        counts = result['counts']
        
        # Update stat boxes
        self.stat_total.findChild(QLabel).setText(str(counts['TOTAL']))
        
        error_label = self.stat_errors.findChild(QLabel)
        error_count_label = error_label.parent().findChild(QLabel)
        error_count_label.setText(str(counts['ERRORS']))
        
        warning_label = self.stat_warnings.findChild(QLabel)
        warning_count_label = warning_label.parent().findChild(QLabel)
        warning_count_label.setText(str(counts['WARNINGS']))
        
        info_label = self.stat_info.findChild(QLabel)
        info_count_label = info_label.parent().findChild(QLabel)
        info_count_label.setText(str(counts['INFO']))
        
        # Update health status
        if counts['ERRORS'] == 0 and counts['WARNINGS'] == 0:
            health_text = "✓ HEALTHY"
            health_color = "#2ecc71"
        elif counts['ERRORS'] / max(counts['TOTAL'], 1) > 0.2:
            health_text = "✗ CRITICAL"
            health_color = "#e74c3c"
        elif counts['ERRORS'] > 0:
            health_text = "⚠ WARNING"
            health_color = "#f39c12"
        else:
            health_text = "▲ GOOD"
            health_color = "#27ae60"
        
        health_label = self.stat_health.findChild(QLabel)
        health_count_label = health_label.parent().findChild(QLabel)
        health_count_label.setText(health_text)
        health_count_label.setStyleSheet(f"color: {health_color}; font-size: 18px; font-weight: bold;")
        
        # Update charts
        if result['top_errors']:
            self.error_chart_canvas.plot_error_frequency(result['top_errors'])
        if result['patterns']:
            self.pattern_chart_canvas.plot_error_patterns(result['patterns'])
    
    def update_log_table(self):
        """Update the log table with filtered data."""
        if not self.analyzer:
            return
        
        filter_level = self.table_filter_combo.currentText()
        
        # Filter logs
        if filter_level == "All":
            logs_to_show = self.analyzer.logs
        else:
            # Get logs for the selected level
            if filter_level == "ERROR":
                logs_to_show = [log['raw'] for log in self.analyzer.errors]
            elif filter_level == "WARNING":
                logs_to_show = [log['raw'] for log in self.analyzer.warnings]
            elif filter_level == "INFO":
                logs_to_show = [log['raw'] for log in self.analyzer.infos]
            else:
                logs_to_show = [log['raw'] for log in self.analyzer.unknowns]
        
        # Clear table
        self.log_table.setRowCount(0)
        
        # Parse and populate
        import re
        pattern = r'\[?(.*?)\]?\s*(ERROR|WARNING|INFO|DEBUG|CRITICAL):\s*(.*)'
        
        for idx, log_line in enumerate(logs_to_show[:1000]):  # Limit to 1000 for performance
            match = re.match(pattern, log_line, re.IGNORECASE)
            
            row = self.log_table.rowCount()
            self.log_table.insertRow(row)
            
            if match:
                timestamp = match.group(1) if match.group(1) else "N/A"
                level = match.group(2).upper()
                message = match.group(3)
            else:
                timestamp = "N/A"
                level = "UNKNOWN"
                message = log_line
            
            # Add items
            self.log_table.setItem(row, 0, QTableWidgetItem(timestamp))
            
            level_item = QTableWidgetItem(level)
            # Color code by level
            if level == "ERROR":
                level_item.setForeground(QColor("#e74c3c"))
            elif level == "WARNING":
                level_item.setForeground(QColor("#f39c12"))
            elif level == "INFO":
                level_item.setForeground(QColor("#27ae60"))
            
            self.log_table.setItem(row, 1, level_item)
            self.log_table.setItem(row, 2, QTableWidgetItem(message))
            self.log_table.setItem(row, 3, QTableWidgetItem(str(idx)))
    
    def perform_search(self):
        """Perform search on logs."""
        if not self.analyzer:
            return
        
        search_text = self.search_input.text().lower()
        search_level = self.search_level.currentText()
        
        self.search_table.setRowCount(0)
        
        # Search through all logs
        all_logs = (self.analyzer.errors + self.analyzer.warnings + 
                   self.analyzer.infos + self.analyzer.unknowns)
        
        results = []
        import re
        pattern = r'\[?(.*?)\]?\s*(ERROR|WARNING|INFO|DEBUG|CRITICAL):\s*(.*)'
        
        for idx, log_entry in enumerate(all_logs):
            message = log_entry.get('message', '').lower()
            level = log_entry.get('level', 'UNKNOWN')
            
            # Filter by level
            if search_level != "All" and level != search_level:
                continue
            
            # Search by keyword
            if search_text and search_text not in message:
                continue
            
            results.append((log_entry, idx))
        
        # Display results
        for log_entry, idx in results[:500]:  # Limit to 500 results
            row = self.search_table.rowCount()
            self.search_table.insertRow(row)
            
            timestamp = log_entry.get('timestamp', 'N/A')
            level = log_entry.get('level', 'UNKNOWN')
            message = log_entry.get('message', '')
            
            self.search_table.setItem(row, 0, QTableWidgetItem(timestamp))
            
            level_item = QTableWidgetItem(level)
            if level == "ERROR":
                level_item.setForeground(QColor("#e74c3c"))
            elif level == "WARNING":
                level_item.setForeground(QColor("#f39c12"))
            
            self.search_table.setItem(row, 1, level_item)
            self.search_table.setItem(row, 2, QTableWidgetItem(message))
            self.search_table.setItem(row, 3, QTableWidgetItem(str(idx)))
        
        self.search_result_label.setText(f"Results: {len(results)}")
    
    def update_error_tab(self, result: dict):
        """Update error detection tab."""
        patterns = result['patterns']
        
        # Populate error patterns table
        self.error_patterns_table.setRowCount(0)
        
        total_errors = result['counts']['ERRORS']
        
        for pattern_name, count in sorted(patterns.items(), key=lambda x: x[1], reverse=True):
            if count > 0:
                row = self.error_patterns_table.rowCount()
                self.error_patterns_table.insertRow(row)
                
                percentage = (count / total_errors * 100) if total_errors > 0 else 0
                
                self.error_patterns_table.setItem(row, 0, QTableWidgetItem(pattern_name))
                self.error_patterns_table.setItem(row, 1, QTableWidgetItem(str(count)))
                self.error_patterns_table.setItem(row, 2, QTableWidgetItem(f"{percentage:.1f}%"))
        
        # Plot distribution
        if result['top_errors']:
            self.distrib_chart_canvas.plot_error_frequency(result['top_errors'])
    
    def update_stats_tab(self, result: dict):
        """Update statistics tab."""
        counts = result['counts']
        
        # Generate summary text
        summary = f"""
        📊 LOG FILE ANALYSIS SUMMARY
        {'='*50}
        
        Total Log Entries:     {counts['TOTAL']}
        
        Breakdown by Level:
        • ERROR     {counts['ERRORS']:6d}  ({counts['ERRORS']/max(counts['TOTAL'],1)*100:5.1f}%)
        • WARNING   {counts['WARNINGS']:6d}  ({counts['WARNINGS']/max(counts['TOTAL'],1)*100:5.1f}%)
        • INFO      {counts['INFO']:6d}  ({counts['INFO']/max(counts['TOTAL'],1)*100:5.1f}%)
        • UNKNOWN   {counts['UNKNOWN']:6d}  ({counts['UNKNOWN']/max(counts['TOTAL'],1)*100:5.1f}%)
        
        Top Errors:
        """
        
        for idx, (error, freq) in enumerate(result['top_errors'][:5], 1):
            summary += f"        {idx}. [{freq}] {error}\n"
        
        summary += "\n        Error Patterns:\n"
        for pattern, count in sorted(result['patterns'].items(), key=lambda x: x[1], reverse=True)[:8]:
            if count > 0:
                summary += f"        • {pattern}: {count}\n"
        
        self.summary_text.setText(summary)
        
        # Plot distribution pie chart
        self.pie_chart_canvas.plot_log_level_distribution(counts)
    
    def export_analysis(self):
        """Export analysis report to JSON."""
        if not self.analyzer:
            QMessageBox.warning(self, "No Analysis", "Please analyze a log file first")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Analysis Report",
            f"log_analysis_{Path(self.current_log_file).stem}.json",
            "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                self.analyzer.export_to_json(file_path)
                QMessageBox.information(self, "Success", f"Report exported to {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", str(e))
    
    def clear_analysis(self):
        """Clear all analysis data."""
        self.analyzer = None
        self.analysis_data = None
        self.current_log_file = None
        self.file_label.setText("No file selected")
        
        # Clear all tables
        self.log_table.setRowCount(0)
        self.search_table.setRowCount(0)
        self.error_patterns_table.setRowCount(0)
        
        # Clear charts
        for canvas in [self.error_chart_canvas, self.pattern_chart_canvas, 
                      self.distrib_chart_canvas, self.pie_chart_canvas]:
            canvas.axes.clear()
            canvas.draw()
        
        self.statusBar.showMessage("Analysis cleared")
    
    def refresh_analysis(self):
        """Refresh the current analysis."""
        if self.current_log_file:
            self.analyze_file(self.current_log_file)
    
    def show_about(self):
        """Show about dialog."""
        QMessageBox.information(
            self,
            "About Log File Analyzer",
            "Log File Analyzer v2.0\n\n"
            "Professional DevOps Log Analysis Tool\n\n"
            "Features:\n"
            "• File upload and log parsing\n"
            "• Error frequency charts\n"
            "• Log table viewer\n"
            "• Search and filtering\n"
            "• Error pattern detection\n"
            "• JSON export\n\n"
            "Built with PySide6, Pandas & Matplotlib"
        )


def main():
    """Main entry point for the GUI application."""
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("Log File Analyzer")
    app.setApplicationVersion("2.0")
    
    window = LogFileAnalyzerGUI()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
