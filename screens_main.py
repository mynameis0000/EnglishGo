from PyQt5.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

class MainScreen(QWidget):
    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget
        self.initUI()

    def initUI(self):
        self.setStyleSheet("background-color: #F3F4F6;")
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        self.title_label = QLabel('대시보드', self)
        self.title_label.setFont(QFont('Arial', 20, QFont.Bold))
        self.title_label.setStyleSheet("color: #1F2937; margin-bottom: 60px;")
        self.title_label.setAlignment(Qt.AlignCenter)


        self.dex_btn = QPushButton('내 단어 도감 📖', self)
        self.dex_btn.setFixedSize(240, 70)
        self.dex_btn.setStyleSheet("""
            QPushButton {
                background-color: #10B981;
                color: white;
                font-size: 16px;
                font-weight: bold;
                border-radius: 15px;
            }
            QPushButton:hover { background-color: #059669; }
        """)
        self.dex_btn.clicked.connect(self.on_dex_click)

        # [카메라 버튼]
        self.camera_btn = QPushButton('카메라 켜기 📷', self)
        self.camera_btn.setFixedSize(240, 70)
        self.camera_btn.setStyleSheet("""
            QPushButton {
                background-color: #3B82F6;
                color: white;
                font-size: 16px;
                font-weight: bold;
                border-radius: 15px;
                margin-top: 20px;
            }
            QPushButton:hover { background-color: #2563EB; }
        """)
        self.camera_btn.clicked.connect(self.on_camera_click)

        layout.addWidget(self.title_label)
        layout.addWidget(self.dex_btn)
        layout.addWidget(self.camera_btn)
        self.setLayout(layout)

    # screens_main.py 의 on_dex_click 함수 수정
    def on_dex_click(self):
        print("📖 도감 화면 스택으로 진입합니다.")
        # 3번 인덱스(DexScreen)를 불러와서 최신 DB 목록을 새로고침(Load)합니다.
        self.stacked_widget.widget(3).load_collected_data()
        # 화면을 도감 화면으로 전환
        self.stacked_widget.setCurrentIndex(3)
        
    def on_camera_click(self):
        print("📷 인앱 카메라 화면 스택으로 진입합니다.")
        # 2번 인덱스(CameraScreen)를 찾아 카메라 하드웨어 작동 시작
        self.stacked_widget.widget(2).start_camera()
        # 화면을 카메라 스크린으로 전환
        self.stacked_widget.setCurrentIndex(2)

        