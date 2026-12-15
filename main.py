import os
import sys

if getattr(sys, "frozen", False):
	app_dir = os.path.dirname(sys.executable)
	os.chdir(app_dir)
	sys.path.insert(0, app_dir)

try:
	# standar imports
	from .imports import *

	# frontend imports
	from .views.view_login import ViewLogin
	from .views.view_function_test import ViewFunctionTest
	from .views.view_main_window import ViewMainWindow
	from .views.view_main_zone import ViewMainZone
	from .views.view_dialog_message_box import ViewDialogMessageBox
	from .views.view_dialog_thickness_setting import ViewDialogThicknessSetting
	from .views.view_dialog_coordinates import ViewDialogCoordinates
	from .views.view_dialog_register_forklifts import ViewDialogRegisterForklifts
	from .views.view_dialog_database_setting import ViewDialogDatabaseSetting
	from .views.view_dialog_database_moxa_setting import ViewDialogDatabaseMoxaSetting
	from .views.view_dialog_about import ViewDialogAbout
	from .views.view_dialog_barcode_unlock_violation import ViewDialogBarcodeUnlockViolation

	# # backend imports
	from .backend.back_license_validator import LicenseExpiredError, LicenseValidator
	from .backend.back_database_connection_general import BackConnectionDatabase
	# from .backend.back_get_timestamp_color import GetTimestampColor
	# from .backend.back_database_connection_general import BackConnectionDatabase
	# from .backend.back_database_connection_moxa import BackConnectionDatabaseMoxa
	# from .backend.back_camera_connection_status import BackCameraConnectionStatus
	# from .backend.back_moxa_forklift_connection import BackMoxaForkliftConnection
	# from .backend.back_update_to_zero import BackUpdatetoZero

except ImportError:
	# standar imports
	from imports import *

	# frontend imports
	from views.view_login import ViewLogin
	from views.view_function_test import ViewFunctionTest
	from views.view_main_window import ViewMainWindow
	from views.view_main_zone import ViewMainZone
	from views.view_dialog_message_box import ViewDialogMessageBox
	from views.view_dialog_thickness_setting import ViewDialogThicknessSetting
	from views.view_dialog_coordinates import ViewDialogCoordinates
	from views.view_dialog_register_forklifts import ViewDialogRegisterForklifts
	from views.view_dialog_database_setting import ViewDialogDatabaseSetting
	from views.view_dialog_database_moxa_setting import ViewDialogDatabaseMoxaSetting
	from views.view_dialog_about import ViewDialogAbout
	from views.view_dialog_barcode_unlock_violation import ViewDialogBarcodeUnlockViolation
 
	
	# # backend imports
	# from backend.back_get_timestamp_color import GetTimestampColor
	# from backend.back_database_connection_general import BackConnectionDatabase
	# from backend.back_database_connection_moxa import BackConnectionDatabaseMoxa
	# from backend.back_camera_connection_status import BackCameraConnectionStatus
	# from backend.back_moxa_forklift_connection import BackMoxaForkliftConnection
	# from backend.back_update_to_zero import BackUpdatetoZero
	from backend.back_database_connection_general import BackConnectionDatabase
	from backend.back_license_validator import LicenseExpiredError, LicenseValidator

# TEST IMPORTS
# from views.view_dialog_camera_loss_connection import ViewDialogCameraLossConnection


def show_license_error_dialog(title, message, app_icon):
	dialog = QDialog()
	dialog.setObjectName("licenseErrorDialog")
	dialog.setWindowTitle(title)
	dialog.setWindowIcon(app_icon)
	dialog.setModal(True)
	dialog.setStyleSheet("""
		QDialog#licenseErrorDialog {
			background-color: #f7faff;
			color: #202b3c;
			font-family: 'Segoe UI', Arial, sans-serif;
		}
		QLabel#licenseErrorMessage {
			color: #24364d;
			font-size: 15px;
			font-weight: 600;
		}
		QPushButton#licenseErrorOkButton {
			background-color: #1769aa;
			color: #ffffff;
			border: 1px solid #1769aa;
			border-radius: 9px;
			min-width: 96px;
			min-height: 38px;
			padding: 8px 18px;
			font-weight: 700;
		}
		QPushButton#licenseErrorOkButton:hover {
			background-color: #12598f;
			border-color: #12598f;
		}
		QPushButton#licenseErrorOkButton:pressed {
			background-color: #0e4d7d;
		}
	""")

	layout = QVBoxLayout(dialog)
	layout.setContentsMargins(20, 18, 20, 18)
	layout.setSpacing(18)

	message_row = QHBoxLayout()
	message_row.setSpacing(14)
	icon_label = QLabel()
	icon_label.setObjectName("licenseErrorIcon")
	icon_label.setPixmap(
		ViewDialogMessageBox._make_icon_pixmap(QMessageBox.Critical)
	)
	icon_label.setFixedSize(56, 56)
	icon_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)

	message_label = QLabel(message)
	message_label.setObjectName("licenseErrorMessage")
	message_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
	message_label.setWordWrap(True)
	message_label.setMinimumWidth(0)
	message_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

	message_row.addWidget(icon_label, 0, Qt.AlignTop)
	message_row.addWidget(message_label, 1)
	layout.addLayout(message_row)

	button_row = QHBoxLayout()
	button_row.addStretch()
	ok_button = QPushButton("OK")
	ok_button.setObjectName("licenseErrorOkButton")
	ok_button.setCursor(QCursor(Qt.PointingHandCursor))
	ok_button.setDefault(True)
	ok_button.clicked.connect(dialog.accept)
	button_row.addWidget(ok_button)
	layout.addLayout(button_row)

	dialog.setMinimumWidth(420)
	dialog.setMaximumWidth(560)
	dialog.adjustSize()
	dialog.exec_()


if __name__ == "__main__":
	app = QApplication(sys.argv)
	validator = LicenseValidator("licenses/license.lic")
 
	assets_icon_dir = os.path.join(
		os.path.dirname(os.path.abspath(__file__)),
		"assets",
		"icons",
	)
	app_icon = QIcon(os.path.join(assets_icon_dir, "icon.ico"))
	guarantee_icon = QIcon(os.path.join(assets_icon_dir, "guarantee.ico"))
	app.setWindowIcon(guarantee_icon)
 
	try:
		is_valid = validator.validate()
	except LicenseExpiredError as error:
		show_license_error_dialog(
			"License Expired Boss, Contact Support",
			str(error),
			guarantee_icon,
		)
		sys.exit(1)
	except (FileNotFoundError, ValueError) as error:
		show_license_error_dialog(
			"License Validation Error",
			str(error)
			+ "<span style='color: #ff0000;'> Jangan copy program/aplikasi orang sembarangan, IJIN DULU BOSS</span>",
			guarantee_icon,
		)
		sys.exit(1)
  
	if is_valid:
		app.setWindowIcon(app_icon)
		window = ViewLogin()
		# window = ViewFunctionTest()
		# window = ViewMainWindow()
  
		# window = ViewDialogThicknessSetting()
		# window = ViewDialogCoordinates()
		# window = ViewDialogRegisterForklifts(BackConnectionDatabase())
		# window = ViewDialogDatabaseMoxaSetting()
		# window = ViewDialogAbout()
		# window = ViewDialogBarcodeUnlockViolation()
		# window.show()
		# window.showMaximized()
		window.showFullScreen()
		sys.exit(app.exec_())
		
  
		# QMessageBox.information(None, "License is Valid", "The license is valid.")
		# sys.exit(0)

  
		# ============================ TESTING CODE ========================================
		# test_connection_db = BackConnectionDatabase()  
		# test_connection_db.check_connection()

		# test_connection_db_moxa = BackMoxaForkliftConnection()
		# test_connection_db_moxa.start()

		# test_update_to_zero = BackUpdatetoZero()
		# test_update_to_zero.update_signal_to_zero()

		# app = QApplication(sys.argv)
		# test_dialog_camera_loss = ViewDialogCameraLossConnection()
		# test_dialog_camera_loss.show()
		# sys.exit(app.exec_())