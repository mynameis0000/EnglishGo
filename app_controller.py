import sys
from PyQt5.QtWidgets import QApplication, QStackedWidget

from screens_logo import LogoScreen
from screens_main import MainScreen
from screens_camera import CameraScreen
from screens_dex import DexScreen  # 새로 만든 도감 화면 임포트

class AppController(QStackedWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('EnglishGo')
        self.setFixedSize(360, 640)

        # 화면 등록
        self.logo_screen = LogoScreen(self)
        self.main_screen = MainScreen(self)
        self.camera_screen = CameraScreen(self)
        self.dex_screen = DexScreen(self)  # 인스턴스 생성

        self.addWidget(self.logo_screen)   # Index 0
        self.addWidget(self.main_screen)   # Index 1
        self.addWidget(self.camera_screen) # Index 2
        self.addWidget(self.dex_screen)    # Index 3 (추가)

        self.setCurrentIndex(0)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    controller = AppController()
    controller.show()
    sys.exit(app.exec_())