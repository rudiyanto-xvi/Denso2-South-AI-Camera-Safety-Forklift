from imports import QDialog
from views.view_dialog_barcode_auth import ViewDialogBarcodeAuth
from views.view_dialog_reason import ViewDialogReason


class ViewDialogBarcodeUnlockViolation(ViewDialogBarcodeAuth):
    WINDOW_TITLE = "Input Barcode for Unlock Violation"
    EYEBROW = "VIOLATION ACCESS"
    HEADING = "Unlock Violation"
    SUBTITLE = "Only leaders or administrators can unlock a violation."
    DENIED_MESSAGE = "Access denied. Only leaders or administrators can unlock a violation."
    ACTION = "UNLOCK VIOLATION"
    DATABASE_ERROR_REASON = "Database error while verifying unlock barcode"
    AUTHORIZED_MESSAGE = "Authorized to unlock a violation"

    def _on_authorized(self):
        self.hide()
        if self.show_dialog_reason("Reason for Unlocking Violation"):
            self.accept()
        else:
            self.reject()

    def show_dialog_reason(self, title):
        dialog = ViewDialogReason(
            self.parent(),
            title,
            unlocked_by=(self.user or {}).get("username"),
            violation_ids=getattr(self.parent(), "violation_ids", []),
        )
        if dialog.exec_() == QDialog.Accepted:
            self.reason = dialog.reason
            return True
        return False
