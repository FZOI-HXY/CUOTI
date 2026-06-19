import sys
import requests
import json
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit,
    QFileDialog, QProgressBar, QMessageBox, QGroupBox, QFormLayout,
    QSpinBox, QStatusBar, QTableWidget, QTableWidgetItem, QHeaderView,
    QSplitter, QCheckBox, QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QPixmap, QIcon

class ConfigTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        server_group = QGroupBox("服务器配置")
        server_layout = QFormLayout()
        
        self.host_edit = QLineEdit()
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        
        server_layout.addRow("主机地址:", self.host_edit)
        server_layout.addRow("端口:", self.port_spin)
        server_group.setLayout(server_layout)
        
        ocr_group = QGroupBox("OCR API配置")
        ocr_layout = QFormLayout()
        
        self.api_key_edit = QLineEdit()
        self.secret_key_edit = QLineEdit()
        self.secret_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        
        ocr_layout.addRow("API Key:", self.api_key_edit)
        ocr_layout.addRow("Secret Key:", self.secret_key_edit)
        ocr_group.setLayout(ocr_layout)
        
        upload_group = QGroupBox("上传配置")
        upload_layout = QFormLayout()
        
        self.max_size_spin = QSpinBox()
        self.max_size_spin.setRange(1, 100)
        
        upload_layout.addRow("最大文件大小(MB):", self.max_size_spin)
        upload_group.setLayout(upload_layout)
        
        self.save_btn = QPushButton("保存配置")
        self.save_btn.clicked.connect(self.save_config)
        
        layout.addWidget(server_group)
        layout.addWidget(ocr_group)
        layout.addWidget(upload_group)
        layout.addWidget(self.save_btn)
        layout.addStretch()
        
        self.setLayout(layout)
    
    def load_config(self):
        try:
            response = requests.get("http://localhost:8080/api/config")
            if response.status_code == 200:
                config = response.json()
                self.host_edit.setText(config["server"]["host"])
                self.port_spin.setValue(config["server"]["port"])
                self.api_key_edit.setText(config["ocr"]["paddle_api_key"])
                self.secret_key_edit.setText("******" if config["ocr"]["paddle_secret_key"] else "")
                self.max_size_spin.setValue(config["upload"]["max_size_mb"])
        except Exception as e:
            QMessageBox.warning(self, "警告", f"加载配置失败: {str(e)}")
    
    def save_config(self):
        try:
            data = {
                "server_host": self.host_edit.text(),
                "server_port": self.port_spin.value(),
                "paddle_api_key": self.api_key_edit.text(),
                "paddle_secret_key": self.secret_key_edit.text() if self.secret_key_edit.text() != "******" else "",
                "max_upload_size": self.max_size_spin.value()
            }
            response = requests.post("http://localhost:8080/api/config", json=data)
            if response.status_code == 200:
                QMessageBox.information(self, "成功", "配置保存成功")
            else:
                QMessageBox.warning(self, "失败", f"保存失败: {response.json().get('detail', '未知错误')}")
        except Exception as e:
            QMessageBox.warning(self, "错误", f"保存配置失败: {str(e)}")

class ProcessTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        top_layout = QHBoxLayout()
        self.select_btn = QPushButton("选择图片")
        self.select_btn.clicked.connect(self.select_image)
        self.process_btn = QPushButton("开始处理")
        self.process_btn.clicked.connect(self.process_image)
        self.process_btn.setEnabled(False)
        
        top_layout.addWidget(self.select_btn)
        top_layout.addWidget(self.process_btn)
        
        self.image_path_label = QLabel("未选择图片")
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        self.original_label = QLabel("原始图片")
        self.original_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.original_image = QLabel()
        self.original_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_layout.addWidget(self.original_label)
        left_layout.addWidget(self.original_image)
        left_widget.setLayout(left_layout)
        
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        self.masked_label = QLabel("处理后图片")
        self.masked_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.masked_image = QLabel()
        self.masked_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.masked_label)
        right_layout.addWidget(self.masked_image)
        right_widget.setLayout(right_layout)
        
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setPlaceholderText("识别结果将显示在这里...")
        
        layout.addLayout(top_layout)
        layout.addWidget(self.image_path_label)
        layout.addWidget(self.progress_bar)
        layout.addWidget(splitter)
        layout.addWidget(self.result_text)
        
        self.setLayout(layout)
        
        self.selected_file = None
    
    def select_image(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片文件 (*.jpg *.jpeg *.png *.bmp)"
        )
        if file_path:
            self.selected_file = file_path
            self.image_path_label.setText(file_path)
            self.process_btn.setEnabled(True)
            
            pixmap = QPixmap(file_path)
            pixmap = pixmap.scaled(400, 400, Qt.AspectRatioMode.KeepAspectRatio)
            self.original_image.setPixmap(pixmap)
            self.masked_image.clear()
            self.result_text.clear()
    
    def process_image(self):
        if not self.selected_file:
            QMessageBox.warning(self, "警告", "请先选择图片")
            return
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.process_btn.setEnabled(False)
        
        self.thread = ProcessThread(self.selected_file)
        self.thread.progress.connect(self.update_progress)
        self.thread.finished.connect(self.process_finished)
        self.thread.error.connect(self.process_error)
        self.thread.start()
    
    def update_progress(self, value):
        self.progress_bar.setValue(value)
    
    def process_finished(self, result):
        self.progress_bar.setVisible(False)
        self.process_btn.setEnabled(True)
        
        if result.get("masked_image"):
            pixmap = QPixmap(result["masked_image"])
            pixmap = pixmap.scaled(400, 400, Qt.AspectRatioMode.KeepAspectRatio)
            self.masked_image.setPixmap(pixmap)
        
        if result.get("ocr_result"):
            words = result["ocr_result"].get("words_result", [])
            text = "\n".join([f"{i+1}. {w['words']}" for i, w in enumerate(words)])
            self.result_text.setText(text)
        
        QMessageBox.information(self, "成功", f"处理完成！检测到 {result.get('detected_images', 0)} 个图片区域")
    
    def process_error(self, error):
        self.progress_bar.setVisible(False)
        self.process_btn.setEnabled(True)
        QMessageBox.critical(self, "错误", str(error))

class ProcessThread(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path
    
    def run(self):
        try:
            self.progress.emit(10)
            
            with open(self.file_path, "rb") as f:
                files = {"file": (os.path.basename(self.file_path), f, "image/jpeg")}
            
            self.progress.emit(30)
            
            response = requests.post("http://localhost:8080/api/process-image", files=files)
            
            self.progress.emit(80)
            
            if response.status_code == 200:
                result = response.json()
                self.progress.emit(100)
                self.finished.emit(result.get("data", {}))
            else:
                self.error.emit(response.json().get("detail", "处理失败"))
        except Exception as e:
            self.error.emit(str(e))

class LogTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_logs)
        self.timer.start(5000)
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        
        self.refresh_btn = QPushButton("刷新日志")
        self.refresh_btn.clicked.connect(self.refresh_logs)
        
        layout.addWidget(self.refresh_btn)
        layout.addWidget(self.log_text)
        
        self.setLayout(layout)
        self.refresh_logs()
    
    def refresh_logs(self):
        try:
            response = requests.get("http://localhost:8000/api/logs?lines=100")
            if response.status_code == 200:
                logs = response.json().get("logs", [])
                self.log_text.setText("\n".join(logs))
                self.log_text.verticalScrollBar().setValue(self.log_text.verticalScrollBar().maximum())
        except Exception as e:
            self.log_text.setText(f"获取日志失败: {str(e)}")

class StatsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_stats)
        self.timer.start(10000)
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        self.stats_group = QGroupBox("系统统计")
        stats_layout = QFormLayout()
        
        self.upload_count = QLabel("0")
        self.report_count = QLabel("0")
        self.api_status = QLabel("未配置")
        
        stats_layout.addRow("已上传图片:", self.upload_count)
        stats_layout.addRow("已生成报告:", self.report_count)
        stats_layout.addRow("API Key状态:", self.api_status)
        
        self.stats_group.setLayout(stats_layout)
        
        self.status_label = QLabel("服务状态:")
        self.status_value = QLabel("<font color='red'>未连接</font>")
        
        layout.addWidget(self.status_label)
        layout.addWidget(self.status_value)
        layout.addWidget(self.stats_group)
        layout.addStretch()
        
        self.setLayout(layout)
        self.refresh_stats()
    
    def refresh_stats(self):
        try:
            response = requests.get("http://localhost:8080/api/statistics")
            if response.status_code == 200:
                stats = response.json()
                self.upload_count.setText(str(stats.get("uploaded_images", 0)))
                self.report_count.setText(str(stats.get("generated_reports", 0)))
                self.api_status.setText(
                    "<font color='green'>已配置</font>" if stats.get("api_key_configured") else "<font color='red'>未配置</font>"
                )
                self.status_value.setText("<font color='green'>运行中</font>")
            else:
                self.status_value.setText("<font color='red'>异常</font>")
        except Exception as e:
            self.status_value.setText("<font color='red'>未连接</font>")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("错题管理系统服务端")
        self.setGeometry(100, 100, 1000, 700)
        
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        
        self.tabs = QTabWidget()
        
        self.config_tab = ConfigTab()
        self.process_tab = ProcessTab()
        self.log_tab = LogTab()
        self.stats_tab = StatsTab()
        
        self.tabs.addTab(self.stats_tab, "系统状态")
        self.tabs.addTab(self.process_tab, "图片处理")
        self.tabs.addTab(self.config_tab, "系统配置")
        self.tabs.addTab(self.log_tab, "日志查看")
        
        self.layout.addWidget(self.tabs)
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")
        
        self.tabs.currentChanged.connect(self.on_tab_changed)
    
    def on_tab_changed(self, index):
        if index == 2:
            self.config_tab.load_config()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())