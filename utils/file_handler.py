import os
import uuid
from werkzeug.utils import secure_filename


def allowed_file(filename: str, allowed_extensions: set) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def save_uploaded_file(file_storage, destination_folder: str, allowed_extensions: set):
    """Persist an uploaded file safely with a UUID prefix; return filename or None."""
    if not file_storage or not file_storage.filename:
        return None
    original = secure_filename(file_storage.filename)
    if not original or not allowed_file(original, allowed_extensions):
        return None
    os.makedirs(destination_folder, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex[:12]}_{original}"
    full_path = os.path.join(destination_folder, unique_name)
    file_storage.save(full_path)
    return unique_name


def remove_uploaded_file(destination_folder: str, filename: str) -> None:
    """Delete a stored upload if it exists safely inside destination_folder."""
    if not filename:
        return
    safe_name = os.path.basename(filename)
    target = os.path.join(destination_folder, safe_name)
    if os.path.isfile(target):
        try:
            os.remove(target)
        except OSError:
            pass
