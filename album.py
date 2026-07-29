import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QHBoxLayout, 
    QPushButton, QVBoxLayout, QLabel, QFileDialog, QMessageBox
)
from PyQt6.QtGui import QPixmap, QTransform, QPainter, QLinearGradient, QColor, QPen
from PyQt6.QtCore import Qt, QPropertyAnimation, pyqtProperty, QEasingCurve, QDir


class FlipSheetWidget(QWidget):
    """
    Widget đại diện cho MỘT TỜ GIẤY lật theo chiều âm (-180°).
    Góc xoay angle chạy trong khoảng từ 0° đến -180°.
    """
    def __init__(self, is_left_page=True, parent=None):
        super().__init__(parent)
        self.setMinimumSize(380, 500)
        self.is_left_page = is_left_page
        self._angle = 0
        self.front_pixmap = None
        self.back_pixmap = None

    def set_images(self, front_path, back_path):
        """Đặt ảnh cho Mặt Trước và Mặt Sau của tờ giấy"""
        self.front_pixmap = QPixmap(front_path) if front_path else None
        self.back_pixmap = QPixmap(back_path) if back_path else None
        self.update()

    def get_angle(self):
        return self._angle

    def set_angle(self, angle):
        self._angle = angle
        self.update()

    angle = pyqtProperty(float, get_angle, set_angle)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        w, h = self.width(), self.height()

        # Trục xoay gáy sách trung tâm:
        # Trang Trái: Gáy ở bên Phải (x = w)
        # Trang Phải: Gáy ở bên Trái (x = 0)
        pivot_x = w if self.is_left_page else 0

        transform = QTransform()
        transform.translate(pivot_x, h / 2)
        # Xoay theo chiều âm trục YAxis
        transform.rotate(self._angle, Qt.Axis.YAxis)
        transform.translate(-pivot_x, -h / 2)

        painter.setTransform(transform)

        # Đánh giá mặt hiển thị theo góc âm [0° -> -180°]:
        abs_angle = abs(self._angle)
        is_front_side = abs_angle <= 90
        current_pixmap = self.front_pixmap if is_front_side else self.back_pixmap

        # Nếu đã lật qua góc 90° sang mặt sau, lật đối xứng ảnh để hình không bị ngược
        if not is_front_side:
            painter.translate(w, 0)
            painter.scale(-1, 1)

        # 1. Vẽ Nền giấy
        painter.setBrush(QColor(250, 250, 248))
        painter.setPen(QPen(QColor(210, 210, 210), 1))
        painter.drawRect(0, 0, w - 1, h - 1)

        # 2. Vẽ Ảnh của trang
        if current_pixmap and not current_pixmap.isNull():
            padding = 15
            target_rect = self.rect().adjusted(padding, padding, -padding, -padding)
            scaled_pixmap = current_pixmap.scaled(
                target_rect.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            x = target_rect.x() + (target_rect.width() - scaled_pixmap.width()) // 2
            y = target_rect.y() + (target_rect.height() - scaled_pixmap.height()) // 2
            painter.drawPixmap(x, y, scaled_pixmap)

        # Khôi phục tọa độ nếu vừa scale lật mặt sau
        if not is_front_side:
            painter.scale(-1, 1)
            painter.translate(-w, 0)

        # 3. Vẽ Hiệu ứng Bóng 3D ở gáy
        self._draw_3d_effects(painter, w, h, abs_angle)

    def _draw_3d_effects(self, painter, w, h, abs_angle):
        # A. Bóng gáy cố định
        spine_gradient = QLinearGradient()
        spine_width = 45

        if self.is_left_page:
            spine_gradient.setStart(w - spine_width, 0)
            spine_gradient.setFinalStop(w, 0)
            spine_gradient.setColorAt(0.0, QColor(0, 0, 0, 0))
            spine_gradient.setColorAt(1.0, QColor(0, 0, 0, 150))
        else:
            spine_gradient.setStart(0, 0)
            spine_gradient.setFinalStop(spine_width, 0)
            spine_gradient.setColorAt(0.0, QColor(0, 0, 0, 150))
            spine_gradient.setColorAt(1.0, QColor(0, 0, 0, 0))

        painter.fillRect(0, 0, w, h, spine_gradient)

        # B. Độ tối động khi tờ giấy dựng vuông góc 90°
        angle_diff = 90 - abs(90 - abs_angle)
        shadow_alpha = int((angle_diff / 90.0) * 150)
        
        if shadow_alpha > 0:
            painter.fillRect(0, 0, w, h, QColor(0, 0, 0, shadow_alpha))


class PhotoAlbum3DApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyQt6 Photo Album - Xem & Lật Ảnh 3D")
        self.setGeometry(100, 100, 900, 650)
        self.setStyleSheet("background-color: #2c2c2c;")

        # Danh sách chứa đường dẫn các ảnh đã chọn
        self.images = []
        self.current_page = 0  # Chỉ số trang bên Trái

        self.init_ui()

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QVBoxLayout(main_widget)

        # --- Thanh công cụ phía trên (Thêm/Mở/Xóa ảnh) ---
        top_toolbar = QHBoxLayout()
        
        self.btn_add_files = QPushButton("📁 Thêm ảnh...")
        self.btn_add_folder = QPushButton("📂 Mở thư mục...")
        self.btn_clear = QPushButton("🗑️ Xóa danh sách")

        toolbar_btn_style = """
            QPushButton {
                background-color: #3e3e3e; color: #ffffff; border: 1px solid #555555;
                padding: 8px 15px; border-radius: 4px; font-weight: bold;
            }
            QPushButton:hover { background-color: #4f4f4f; }
            QPushButton:pressed { background-color: #2b2b2b; }
        """
        self.btn_add_files.setStyleSheet(toolbar_btn_style)
        self.btn_add_folder.setStyleSheet(toolbar_btn_style)
        self.btn_clear.setStyleSheet(toolbar_btn_style)

        self.btn_add_files.clicked.connect(self.add_images_dialog)
        self.btn_add_folder.clicked.connect(self.add_folder_dialog)
        self.btn_clear.clicked.connect(self.clear_images)

        top_toolbar.addWidget(self.btn_add_files)
        top_toolbar.addWidget(self.btn_add_folder)
        top_toolbar.addWidget(self.btn_clear)
        top_toolbar.addStretch()

        main_layout.addLayout(top_toolbar)

        # --- Khung chứa Album ảnh ---
        album_container = QWidget()
        album_layout = QHBoxLayout(album_container)
        album_layout.setContentsMargins(10, 10, 10, 10)
        album_layout.setSpacing(0)

        self.left_sheet = FlipSheetWidget(is_left_page=True)
        self.right_sheet = FlipSheetWidget(is_left_page=False)

        album_layout.addWidget(self.left_sheet)
        album_layout.addWidget(self.right_sheet)
        main_layout.addWidget(album_container)

        # --- Điều khiển lật trang phía dưới ---
        controls_layout = QHBoxLayout()
        self.btn_prev = QPushButton("◀ Trang trước")
        self.btn_next = QPushButton("Trang sau ▶")

        btn_style = """
            QPushButton {
                background-color: #4a4a4a; color: white; border: none; 
                padding: 10px 20px; border-radius: 4px; font-weight: bold;
            }
            QPushButton:hover { background-color: #5a5a5a; }
            QPushButton:pressed { background-color: #3a3a3a; }
            QPushButton:disabled { background-color: #222222; color: #666666; }
        """
        self.btn_prev.setStyleSheet(btn_style)
        self.btn_next.setStyleSheet(btn_style)

        self.page_label = QLabel("Chưa có ảnh nào")
        self.page_label.setStyleSheet("color: #cccccc; font-size: 14px;")

        self.btn_prev.clicked.connect(self.prev_page)
        self.btn_next.clicked.connect(self.next_page)

        controls_layout.addWidget(self.btn_prev)
        controls_layout.addWidget(self.page_label)
        controls_layout.addWidget(self.btn_next)

        main_layout.addLayout(controls_layout)
        self.update_pages()

    # --- Các hàm xử lý chọn tệp ảnh ---
    def add_images_dialog(self):
        """Mở dialog chọn một hoặc nhiều file ảnh"""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Chọn file hình ảnh",
            "",
            "Hình ảnh (*.png *.jpg *.jpeg *.bmp *.webp *.gif)"
        )
        if files:
            self.images.extend(files)
            self.update_pages()

    def add_folder_dialog(self):
        """Mở dialog chọn thư mục và tự động đọc toàn bộ tệp ảnh bên trong"""
        folder = QFileDialog.getExistingDirectory(self, "Chọn thư mục chứa ảnh")
        if folder:
            dir_obj = QDir(folder)
            filters = ["*.png", "*.jpg", "*.jpeg", "*.bmp", "*.webp", "*.gif"]
            file_list = dir_obj.entryList(filters, QDir.Filter.Files)
            
            # Chuyển tên file thành đường dẫn tuyệt đối
            full_paths = [dir_obj.absoluteFilePath(f) for f in file_list]
            if full_paths:
                self.images.extend(full_paths)
                self.update_pages()
            else:
                QMessageBox.information(self, "Thông báo", "Không tìm thấy file ảnh hợp lệ trong thư mục này!")

    def clear_images(self):
        """Xóa toàn bộ danh sách ảnh hiện tại"""
        self.images.clear()
        self.current_page = 0
        self.update_pages()

    # --- Các hàm cập nhật và hoạt họa lật trang ---
    def update_pages(self):
        self.left_sheet.set_angle(0)
        self.right_sheet.set_angle(0)

        total_images = len(self.images)

        if total_images == 0:
            self.left_sheet.set_images(None, None)
            self.right_sheet.set_images(None, None)
            self.page_label.setText("Vui lòng nhấn 'Thêm ảnh...' để xem")
            self.btn_prev.setEnabled(False)
            self.btn_next.setEnabled(False)
            return

        img_left = self.images[self.current_page] if self.current_page < total_images else None
        img_right = self.images[self.current_page + 1] if (self.current_page + 1) < total_images else None
        img_next = self.images[self.current_page + 2] if (self.current_page + 2) < total_images else None
        img_prev = self.images[self.current_page - 1] if (self.current_page - 1) >= 0 else None

        self.left_sheet.set_images(front_path=img_left, back_path=img_prev)
        self.right_sheet.set_images(front_path=img_right, back_path=img_next)

        total_spreads = (total_images + 1) // 2
        current_spread = (self.current_page // 2) + 1
        self.page_label.setText(f"Tập ảnh: {current_spread} / {total_spreads} (Tổng số: {total_images} ảnh)")

        # Cập nhật trạng thái bật/tắt của nút bấm
        self.btn_prev.setEnabled(self.current_page >= 2)
        self.btn_next.setEnabled(self.current_page + 2 < total_images)

    def animate_flip(self, target_widget, start_angle, end_angle, on_finish=None):
        self.anim = QPropertyAnimation(target_widget, b"angle")
        self.anim.setDuration(600)
        self.anim.setStartValue(start_angle)
        self.anim.setEndValue(end_angle)
        self.anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        if on_finish:
            self.anim.finished.connect(on_finish)
        self.anim.start()

    def next_page(self):
        if self.current_page + 2 < len(self.images):
            self.right_sheet.raise_()

            def on_flip_complete():
                self.current_page += 2
                self.update_pages()

            self.animate_flip(self.right_sheet, 0, -180, on_flip_complete)

    def prev_page(self):
        if self.current_page >= 2:
            self.left_sheet.raise_()
            self.current_page -= 2
            self.update_pages()

            self.left_sheet.set_angle(-180)

            def on_flip_complete():
                self.update_pages()

            self.animate_flip(self.left_sheet, -180, 0, on_flip_complete)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PhotoAlbum3DApp()
    window.show()
    sys.exit(app.exec())