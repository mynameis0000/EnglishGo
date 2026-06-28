import sqlite3
import threading
from PyQt5.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QScrollArea, QFrame, QGridLayout, QStackedWidget, QInputDialog, QMessageBox
from PyQt5.QtCore import Qt, pyqtSignal, QObject
from PyQt5.QtGui import QFont, QPixmap

# --- 데이터베이스 유틸리티 ---
def get_db_connection():
    conn = sqlite3.connect("english_go.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vocabulary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            word TEXT,
            sentence TEXT,
            image_path TEXT
        )
    """)
    conn.commit()
    return conn


# --- 스레드와 메인 UI간의 통신을 담당할 시그널 클래스 ---
class DexSignals(QObject):
    edit_completed = pyqtSignal(int)  # 수정 완료 시 현재 db_id를 전달하는 신호
    delete_completed = pyqtSignal()   # 삭제 완료 시 목록으로 복귀하라는 신호


# --- 1. 도감 메인 화면: 그리드 형식 (한 줄에 2칸) ---
class DexGridSubView(QFrame):
    def __init__(self, dex_screen_parent):
        super().__init__()
        self.dex_screen_parent = dex_screen_parent
        self.initUI()

    def initUI(self):
        self.setStyleSheet("background-color: white; border: 1px solid #E5E7EB; border-radius: 15px;")
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 20, 15, 10)

        title = QLabel("내 단어 도감 📖", self)
        title.setFont(QFont('Arial', 18, QFont.Bold))
        title.setStyleSheet("color: #111827; border: none; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; } QScrollBar:vertical { border: none; background: #F3F4F6; width: 8px; } QScrollBar::handle:vertical { background: #D1D5DB; border-radius: 4px; }")
        
        self.scroll_content = QWidget()
        self.grid_layout = QGridLayout(self.scroll_content)
        self.grid_layout.setContentsMargins(5, 5, 5, 5)
        self.grid_layout.setHorizontalSpacing(15)
        self.grid_layout.setVerticalSpacing(15)
        self.grid_layout.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        
        self.scroll_area.setWidget(self.scroll_content)
        layout.addWidget(self.scroll_area)

        self.home_btn = QPushButton("대시보드로 돌아가기 🏠", self)
        self.home_btn.setFixedSize(240, 45)
        self.home_btn.setStyleSheet("""
            QPushButton {
                background-color: #4F46E5; color: white; font-size: 14px; font-weight: bold; border-radius: 12px; margin-top: 15px; margin-bottom: 5px;
            }
            QPushButton:hover { background-color: #4338CA; }
        """)
        self.home_btn.clicked.connect(self.go_to_dashboard)
        layout.addWidget(self.home_btn, alignment=Qt.AlignCenter)

        self.setLayout(layout)

    def load_collected_data(self):
        # 기존 그리드 아이템들을 완전히 제거
        for i in reversed(range(self.grid_layout.count())): 
            widget = self.grid_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, word, image_path FROM vocabulary ORDER BY id DESC")
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            no_data = QLabel("아직 수집된 단어가 없습니다. 🎯\n카메라로 Catch해 보세요!", self.scroll_content)
            no_data.setStyleSheet("color: #9CA3AF; border: none; font-size: 14px;")
            no_data.setAlignment(Qt.AlignCenter)
            self.grid_layout.addWidget(no_data, 0, 0, 1, 2, Qt.AlignCenter)
            return

        for i in range((len(rows) + 1) // 2):
            for col in range(2):
                idx = i * 2 + col
                if idx < len(rows):
                    data = rows[idx]
                    
                    card = QFrame(self.scroll_content)
                    card.setFixedSize(145, 175)
                    card.setStyleSheet("""
                        QFrame { background-color: #F9F9FB; border: 1px solid #E5E7EB; border-radius: 12px; }
                        QFrame:hover { background-color: #EEF2FF; }
                    """)
                    card_layout = QVBoxLayout(card)
                    card_layout.setContentsMargins(10, 10, 10, 10)
                    card_layout.setSpacing(5)

                    img_label = QLabel(card)
                    img_label.setFixedSize(125, 125)
                    img_label.setAlignment(Qt.AlignCenter)
                    img_label.setStyleSheet("border: none; background-color: white; border-radius: 8px;")
                    
                    pixmap = QPixmap(data[2])
                    if pixmap.isNull():
                        img_label.setText("IMAGE")
                        img_label.setStyleSheet("border: none; color: #D1D5DB; background-color: #F3F4F6;")
                    else:
                        img_label.setPixmap(pixmap.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    
                    word_label = QLabel(data[1], card)
                    word_label.setFont(QFont('Arial', 11, QFont.Bold))
                    word_label.setStyleSheet("color: #1F2937; border: none;")
                    word_label.setAlignment(Qt.AlignCenter)
                    word_label.setWordWrap(True)

                    card_layout.addWidget(img_label, alignment=Qt.AlignCenter)
                    card_layout.addWidget(word_label, alignment=Qt.AlignCenter)

                    card.mousePressEvent = lambda event, db_id=data[0]: self.dex_screen_parent.show_detail_view(db_id)
                    self.grid_layout.addWidget(card, i, col)

    def go_to_dashboard(self):
        self.dex_screen_parent.stacked_widget.setCurrentIndex(1)


# --- 2. 도감 상세 화면: 단어, 예문, 수정/삭제 버튼 ---
class DexDetailSubView(QFrame):
    def __init__(self, dex_screen_parent):
        super().__init__()
        self.dex_screen_parent = dex_screen_parent
        self.current_db_id = None
        
        # 💡 시그널 인스턴스 생성 및 슬롯 함수 연결
        self.signals = DexSignals()
        self.signals.edit_completed.connect(self.handle_edit_success)
        self.signals.delete_completed.connect(self.handle_delete_success)
        
        self.initUI()

    def initUI(self):
        self.setStyleSheet("background-color: white; border: 1px solid #E5E7EB; border-radius: 15px;")
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 20, 15, 10)

        title_box = QHBoxLayout()
        back_icon = QPushButton("◀", self)
        back_icon.setFixedSize(30, 30)
        back_icon.setStyleSheet("background: none; color: #9CA3AF; font-size: 18px; font-weight: bold; border: none;")
        back_icon.clicked.connect(self.go_back)
        
        title = QLabel("상세보기 🔍", self)
        title.setFont(QFont('Arial', 18, QFont.Bold))
        title.setStyleSheet("color: #111827; border: none; margin-bottom: 10px;")
        
        title_box.addWidget(back_icon, alignment=Qt.AlignLeft)
        title_box.addWidget(title, alignment=Qt.AlignCenter)
        title_box.addStretch()
        layout.addLayout(title_box)

        # 1. 영어 이름 영역
        name_frame = QFrame(self)
        name_frame.setStyleSheet("background-color: #F3F4F6; border-radius: 10px;")
        name_layout = QVBoxLayout(name_frame)
        name_layout.setContentsMargins(10, 10, 10, 10)
        
        self.word_label = QLabel("WORD", self)
        self.word_label.setFont(QFont('Arial', 20, QFont.Bold))
        self.word_label.setStyleSheet("color: #111827; border: none;")
        self.word_label.setAlignment(Qt.AlignCenter)
        name_layout.addWidget(self.word_label)
        layout.addWidget(name_frame)

        # 2. 영어 문구 영역
        sent_frame = QFrame(self)
        sent_frame.setStyleSheet("background-color: #EEF2FF; border-radius: 10px; margin-top: 10px;")
        sent_layout = QVBoxLayout(sent_frame)
        sent_layout.setContentsMargins(10, 10, 10, 10)
        
        self.sentence_label = QLabel("English sentence layer", self)
        self.sentence_label.setFont(QFont('Arial', 12))
        self.sentence_label.setStyleSheet("color: #4F46E5; border: none;")
        self.sentence_label.setWordWrap(True)
        self.sentence_label.setAlignment(Qt.AlignCenter)
        sent_layout.addWidget(self.sentence_label)
        layout.addWidget(sent_frame)

        # 3. 이미지 영역
        self.img_label = QLabel(self)
        self.img_label.setFixedSize(220, 220)
        self.img_label.setStyleSheet("border: 2px solid #E5E7EB; border-radius: 15px; background-color: white; margin-top: 20px;")
        self.img_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.img_label, alignment=Qt.AlignCenter)

        layout.addStretch()

        # 4. 하단 수정/삭제 버튼
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)

        self.edit_btn = QPushButton("수정하기 ✏️", self)
        self.edit_btn.setFixedSize(140, 50)
        self.edit_btn.setStyleSheet("""
            QPushButton { background-color: #10B981; color: white; font-size: 14px; font-weight: bold; border-radius: 12px; }
            QPushButton:hover { background-color: #059669; }
        """)
        self.edit_btn.clicked.connect(self.on_edit_click)

        self.delete_btn = QPushButton("삭제하기 🗑️", self)
        self.delete_btn.setFixedSize(140, 50)
        self.delete_btn.setStyleSheet("""
            QPushButton { background-color: #EF4444; color: white; font-size: 14px; font-weight: bold; border-radius: 12px; }
            QPushButton:hover { background-color: #DC2626; }
        """)
        self.delete_btn.clicked.connect(self.on_delete_click)
        
        btn_layout.addWidget(self.edit_btn)
        btn_layout.addWidget(self.delete_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def load_data(self, db_id):
        self.current_db_id = db_id
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT word, sentence, image_path FROM vocabulary WHERE id = ?", (db_id,))
        data = cursor.fetchone()
        conn.close()
        
        if data:
            self.word_label.setText(data[0])
            self.sentence_label.setText(data[1])
            pixmap = QPixmap(data[2])
            if pixmap.isNull():
                self.img_label.setText("IMAGE")
                self.img_label.setStyleSheet("border: 2px solid #E5E7EB; border-radius: 15px; color: #D1D5DB; background-color: #F3F4F6;")
            else:
                self.img_label.setStyleSheet("border: 2px solid #E5E7EB; border-radius: 15px; background-color: white;")
                self.img_label.setPixmap(pixmap.scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def go_back(self):
        self.dex_screen_parent.grid_view.load_collected_data()
        self.dex_screen_parent.setCurrentIndex(0)

    # ✏️ 수정하기 다이얼로그 호출 및 스레드 위임
    def on_edit_click(self):
        if self.current_db_id is None: return

        new_word, ok1 = QInputDialog.getText(
            self, "단어 수정", "새로운 영어 단어를 입력하세요:", 
            text=self.word_label.text()
        )
        if not ok1 or not new_word.strip(): return

        new_sentence, ok2 = QInputDialog.getText(
            self, "문장 수정", "새로운 영어 문장을 입력하세요:", 
            text=self.sentence_label.text()
        )
        if not ok2 or not new_sentence.strip(): return

        def perform_edit():
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE vocabulary SET word = ?, sentence = ? WHERE id = ?",
                (new_word.strip().upper(), new_sentence.strip(), self.current_db_id)
            )
            conn.commit()
            conn.close()
            
            # 💡 작업 완료 후 메인 UI 스레드에 시그널 발송
            self.signals.edit_completed.emit(self.current_db_id)

        threading.Thread(target=perform_edit, daemon=True).start()

    # 💡 메인 스레드에서 돌아가는 실제 수정UI 새로고침 슬롯
    def handle_edit_success(self, db_id):
        self.load_data(db_id)  # 1. 상세 페이지 새로고침해 적용
        self.dex_screen_parent.grid_view.load_collected_data()  # 2. 백그라운드 그리드 목록도 완벽 갱신

    # 🗑️ 삭제하기 알림창 호출 및 스레드 위임
    def on_delete_click(self):
        if self.current_db_id is None: return

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("단어 삭제")
        msg_box.setText(f"'{self.word_label.text()}' 단어를 도감에서 삭제하시겠습니까?")
        msg_box.setInformativeText("이 작업은 되돌릴 수 없습니다.")
        msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg_box.setDefaultButton(QMessageBox.No)
        msg_box.setStyleSheet("QMessageBox { background-color: white; } QPushButton { min-width: 70px; }")
        
        reply = msg_box.exec_()
        if reply == QMessageBox.No: return
        
        def perform_delete():
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM vocabulary WHERE id = ?", (self.current_db_id,))
            conn.commit()
            conn.close()
            
            # 💡 작업 완료 후 메인 UI 스레드에 시그널 발송
            self.signals.delete_completed.emit()

        threading.Thread(target=perform_delete, daemon=True).start()

    # 💡 메인 스레드에서 돌아가는 실제 삭제 복귀 슬롯
    def handle_delete_success(self):
        self.dex_screen_parent.grid_view.load_collected_data()  # 1. 목록 화면 데이터 새로고침 보장
        self.dex_screen_parent.setCurrentIndex(0)              # 2. 강제로 도감 목록 화면으로 복귀 전환 완료



# --- 3. 도감 화면 전체를 총괄하는 스택 매니저 클래스 ---
class DexScreen(QStackedWidget):
    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget

        self.grid_view = DexGridSubView(self)
        self.detail_view = DexDetailSubView(self)
        
        self.addWidget(self.grid_view)   # Index 0
        self.addWidget(self.detail_view) # Index 1
        
        self.setCurrentIndex(0)

    def load_collected_data(self):
        self.setCurrentIndex(0)
        self.grid_view.load_collected_data()

    def show_detail_view(self, db_id):
        self.detail_view.load_data(db_id)
        self.setCurrentIndex(1)