from __future__ import annotations

from pathlib import Path
from typing import Union

from PyQt5.QtCore import QThread, Qt
from PyQt5.QtGui import QCloseEvent
from PyQt5.QtWidgets import (
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from workers.prime_import_worker import (
    PrimeImportWorker,
)


class MainWindow(QMainWindow):
    def __init__(
        self,
        database_path: Union[str, Path],
    ):
        super().__init__()

        self.database_path = Path(database_path)

        self.import_thread = None
        self.import_worker = None
        self.loading_dialog = None

        self.setWindowTitle(
            "Aging Performance Monitoring"
        )

        self.resize(700, 400)

        self._build_ui()

    def _build_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        self.import_prime_button = QPushButton(
            "Import PRIME"
        )

        self.import_prime_button.setMinimumHeight(40)

        self.import_prime_button.clicked.connect(
            self._choose_prime_excel_file
        )

        layout.addWidget(
            self.import_prime_button
        )

        layout.addStretch()

    def _choose_prime_excel_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file PRIME",
            "",
            "Excel Files (*.xlsx)",
        )

        if not file_path:
            return

        self._start_prime_import(
            excel_path=Path(file_path)
        )

    def _start_prime_import(
        self,
        excel_path: Path,
    ) -> None:
        self.import_prime_button.setEnabled(False)

        self._show_loading_dialog()

        self.import_thread = QThread(self)

        self.import_worker = PrimeImportWorker(
            database_path=self.database_path,
            excel_path=excel_path,
        )

        self.import_worker.moveToThread(
            self.import_thread
        )

        self.import_thread.started.connect(
            self.import_worker.run
        )

        self.import_worker.succeeded.connect(
            self._on_prime_import_success
        )

        self.import_worker.failed.connect(
            self._on_prime_import_failed
        )

        self.import_worker.succeeded.connect(
            self.import_thread.quit
        )

        self.import_worker.failed.connect(
            self.import_thread.quit
        )

        self.import_thread.finished.connect(
            self.import_worker.deleteLater
        )

        self.import_thread.finished.connect(
            self._on_import_thread_finished
        )

        self.import_thread.start()

    def _show_loading_dialog(self) -> None:
        self.loading_dialog = QProgressDialog(
            "Đang import dữ liệu PRIME...\n"
            "Vui lòng không thao tác trong quá trình import.",
            None,
            0,
            0,
            self,
        )

        self.loading_dialog.setWindowTitle(
            "Đang import"
        )

        self.loading_dialog.setWindowModality(
            Qt.ApplicationModal
        )

        self.loading_dialog.setCancelButton(None)

        self.loading_dialog.setMinimumDuration(0)

        self.loading_dialog.setAutoClose(False)

        self.loading_dialog.show()

    def _on_prime_import_success(
        self,
        result,
    ) -> None:
        imported_dates = ", ".join(
            result.imported_dates
        )

        QMessageBox.information(
            self,
            "Import PRIME thành công",
            "Import PRIME thành công.\n\n"
            f"Tên file: {result.file_name}\n"
            f"Số dòng đã import: "
            f"{result.imported_row_count:,}\n"
            f"Số dòng cũ đã xóa: "
            f"{result.deleted_row_count:,}\n"
            f"Ngày dữ liệu: {imported_dates}",
        )

    def _on_prime_import_failed(
        self,
        error_message: str,
    ) -> None:
        QMessageBox.critical(
            self,
            "Import PRIME thất bại",
            error_message,
        )

    def _on_import_thread_finished(self) -> None:
        if self.loading_dialog is not None:
            self.loading_dialog.close()
            self.loading_dialog.deleteLater()
            self.loading_dialog = None

        self.import_prime_button.setEnabled(True)

        if self.import_thread is not None:
            self.import_thread.deleteLater()

        self.import_thread = None
        self.import_worker = None

    def closeEvent(
        self,
        event: QCloseEvent,
    ) -> None:
        if (
            self.import_thread is not None
            and self.import_thread.isRunning()
        ):
            QMessageBox.warning(
                self,
                "Import đang chạy",
                "Không thể đóng ứng dụng khi đang import.",
            )

            event.ignore()
            return

        event.accept()