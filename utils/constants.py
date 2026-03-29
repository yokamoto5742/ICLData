from typing import Dict

JPEG_EXTENSIONS: frozenset = frozenset({'.jpg', '.jpeg'})

FOLDER_CONFIG_KEYS: Dict[str, str] = {
    "右眼 ICLSIZE": "Right_ICLSIZE_path",
    "左眼 ICLSIZE": "Left_ICLSIZE_path",
    "右眼 Real": "Right_Real_path",
    "左眼 Real": "Left_Real_path",
}
