from PyQt5.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

class LogoScreen(QWidget):
    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget  # 화면 전환 컨트롤러
        self.initUI()
        
    def initUI(self):
        self.setStyleSheet("background-color: #F9F9FB;")
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        # 타이틀 및 서브카피
        self.logo_label = QLabel('EnglishGo 🎮', self)
        self.logo_label.setFont(QFont('Arial', 28, QFont.Bold))
        self.logo_label.setStyleSheet("color: #2F3238; margin-bottom: 10px;")
        self.logo_label.setAlignment(Qt.AlignCenter)

        self.sub_label = QLabel('Catch Objects, Collect English!', self)
        self.sub_label.setFont(QFont('Arial', 11))
        self.sub_label.setStyleSheet("color: #8A8D99; margin-bottom: 50px;")
        self.sub_label.setAlignment(Qt.AlignCenter)

        # START 버튼
        self.start_btn = QPushButton('START', self)
        self.start_btn.setFixedSize(200, 50)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #4F46E5;
                color: white;
                font-size: 16px;
                font-weight: bold;
                border-radius: 25px; 
            }
            QPushButton:hover { background-color: #4338CA; }
        """)
        self.start_btn.clicked.connect(self.go_to_main)

        layout.addWidget(self.logo_label)
        layout.addWidget(self.sub_label)
        layout.addWidget(self.start_btn)
        self.setLayout(layout)

    def go_to_main(self):
        print("▶ 메인 화면으로 이동합니다.")
        self.stacked_widget.setCurrentIndex(1) # MainScreen으로 전환