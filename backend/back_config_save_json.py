from imports import *
from backend.back_get_timestamp_color import GetTimestampColor
from views.view_dialog_message_box import ViewDialogMessageBox

class BackConfigSaveJson(QThread):
    def __init__(self):
        super().__init__()
        self.directory = "configs"
        self.config_database = None

    def _show_success_message_and_close(self, title, message, dialog=None):
        parent_dialog = dialog if dialog is not None else QApplication.activeWindow()
        ViewDialogMessageBox.information(title, message, parent_dialog)

        if dialog is not None:
            if hasattr(dialog, "accept"):
                dialog.accept()
            elif hasattr(dialog, "close"):
                dialog.close()
    
    # Save config Database General to JSON file
    def save_config_database(self, config_database, dialog=None):
        self.config_database = config_database
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_database.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_database, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Database General saved to {file_path}")
            self._show_success_message_and_close("Success", "Database General settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Database General: {e}")

    # Load config Database General from JSON file
    def load_config_database(self):
        try:
            file_path = os.path.join(self.directory, "config_database.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Database General file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_database = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Database General loaded from {file_path}")
            return self.config_database
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Database General: {e}")
            return None
        
    # Save config Database Moxa to JSON file
    def save_config_database_moxa(self, config_database_moxa, dialog=None):
        self.config_database_moxa = config_database_moxa
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_database_moxa.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_database_moxa, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Database Moxa saved to {file_path}")
            self._show_success_message_and_close("Success", "Database Moxa settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Database Moxa: {e}")
        
    # Load config Database Moxa from JSON file
    def load_config_database_moxa(self):
        try:
            file_path = os.path.join(self.directory, "config_database_moxa.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Database Moxa file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_database_moxa = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Database Moxa loaded from {file_path}")
            return self.config_database_moxa
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Database Moxa: {e}")
            return None
        
    # save config Camera to JSON file
    def save_config_camera(self, config_camera, dialog=None):
        self.config_camera = config_camera
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_camera.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_camera, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Camera saved to {file_path}")
            self._show_success_message_and_close("Success", "Camera settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Camera: {e}")

    # Load config Camera from JSON file
    def load_config_camera(self):
        try:
            file_path = os.path.join(self.directory, "config_camera.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Camera file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_camera = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Camera loaded from {file_path}")
            return self.config_camera
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Camera: {e}")
            return None
        
    # Save config Model AI to JSON file
    def save_config_model_ai(self, config_model_ai, dialog=None):
        self.config_model_ai = config_model_ai
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_model_ai.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_model_ai, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Model AI saved to {file_path}")
            self._show_success_message_and_close("Success", "Model AI settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Model AI: {e}")

    # Load config Model AI from JSON file
    def load_config_model_ai(self):
        try:
            file_path = os.path.join(self.directory, "config_model_ai.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Model AI file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_model_ai = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Model AI loaded from {file_path}")
            return self.config_model_ai
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Model AI: {e}")
            return None
        
    # save config coordinates to JSON file
    def save_config_coordinates(self, config_coordinates, dialog=None):
        self.config_coordinates = config_coordinates
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_coordinates.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_coordinates, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Coordinates saved to {file_path}")
            self._show_success_message_and_close("Success", "Coordinates settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Coordinates: {e}")
    
    # Load config Coordinates from JSON file
    def load_config_coordinates(self):
        try:
            file_path = os.path.join(self.directory, "config_coordinates.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Coordinates file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_coordinates = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Coordinates loaded from {file_path}")
            return self.config_coordinates
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Coordinates: {e}")
            return None
        
    # Save config compress image to JSON file
    def save_config_compress_image(self, config_compress_image, dialog=None):
        self.config_compress_image = config_compress_image
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_compress_image.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_compress_image, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Compress Image saved to {file_path}")
            self._show_success_message_and_close("Success", "Compress image settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Compress Image: {e}")

    # Load config Compress Image from JSON file
    def load_config_compress_image(self):
        try:
            file_path = os.path.join(self.directory, "config_compress_image.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Compress Image file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_compress_image = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Compress Image loaded from {file_path}")
            return self.config_compress_image
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Compress Image: {e}")
            return None
        
    def save_config_compress_videos(self, config, dialog=None):
        try:
            directory = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "configs")
            os.makedirs(directory, exist_ok=True)
            file_path = os.path.join(directory, "config_compress_videos.json")
            with open(file_path, "w") as json_file:
                json.dump(config, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Compress Videos saved to {file_path}")
            self._show_success_message_and_close("Success", "Compress video settings saved successfully.", dialog=dialog)
            return True
        except (OSError, TypeError, ValueError) as error:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Compress Videos: {error}")
            ViewDialogMessageBox.warning("Save Error", f"Failed to save video compression settings: {error}", dialog)
            return False

    # save config thickness to JSON file
    def save_config_thickness(self, config_thickness, dialog=None):
        self.config_thickness = config_thickness
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_thickness.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_thickness, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Thickness saved to {file_path}")
            self._show_success_message_and_close("Success", "Thickness settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Thickness: {e}")

    # Load config Thickness from JSON file
    def load_config_thickness(self):
        try:
            file_path = os.path.join(self.directory, "config_thickness.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Thickness file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_thickness = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Thickness loaded from {file_path}")
            return self.config_thickness
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Thickness: {e}")
            return None

    # save config directory history
    def save_config_directory_history(self, config_directory_history, dialog=None):
        self.config_directory_history = config_directory_history
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_directory_history.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_directory_history, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Directory History saved to {file_path}")
            self._show_success_message_and_close("Success", "Directory History settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Directory History: {e}")
    
    # Load config Directory History from JSON file
    def load_config_directory_history(self):
        try:
            file_path = os.path.join(self.directory, "config_directory_history.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Directory History file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_directory_history = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Directory History loaded from {file_path}")
            return self.config_directory_history
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Directory History: {e}")
            return None
        
    # save config shift schedule to JSON file
    def save_config_shift_schedule(self, config_shift_schedule, dialog=None):
        self.config_shift_schedule = config_shift_schedule
        try:
            if not os.path.exists(self.directory):
                os.makedirs(self.directory)
            file_path = os.path.join(self.directory, "config_shift_schedule.json")
            with open(file_path, "w") as json_file:
                json.dump(self.config_shift_schedule, json_file, indent=4)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Shift Schedule saved to {file_path}")
            self._show_success_message_and_close("Success", "Shift Schedule settings saved successfully.", dialog=dialog)
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error saving Config Shift Schedule: {e}")

    # Load config Shift Schedule from JSON file
    def load_config_shift_schedule(self):
        try:
            file_path = os.path.join(self.directory, "config_shift_schedule.json")
            if not os.path.exists(file_path):
                print(f"{GetTimestampColor.get_colored_timestamp('WARNING')} Config Shift Schedule file does not exist.")
                return None
            with open(file_path, "r") as json_file:
                self.config_shift_schedule = json.load(json_file)
            print(f"{GetTimestampColor.get_colored_timestamp('INFO')} Config Shift Schedule loaded from {file_path}")
            return self.config_shift_schedule
        except Exception as e:
            print(f"{GetTimestampColor.get_colored_timestamp('ERROR')} Error loading Config Shift Schedule: {e}")
            return None