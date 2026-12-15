import json
import logging
import os
import subprocess
import tempfile

import cv2


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_settings(filename, fields):
    path = os.path.join(PROJECT_ROOT, "configs", filename)
    try:
        with open(path, "r", encoding="utf-8") as config_file:
            config = json.load(config_file)
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Unable to load compression settings {path}: {error}") from error
    if not isinstance(config, dict):
        raise ValueError(f"Compression settings must be an object: {path}")
    values = []
    for key, minimum, maximum in fields:
        value = config.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
            raise ValueError(f"Invalid {key} in compression settings: {path}")
        values.append(value)
    return tuple(values)


def load_image_settings():
    return _load_settings("config_compress_image.json", (
        ("target_size_kb", 10, 10000), ("target_quality", 1, 100),
    ))


def load_video_settings():
    return _load_settings("config_compress_videos.json", (
        ("target_size_kb", 100, 100000),
        ("max_width", 160, 7680),
        ("max_height", 120, 4320),
    ))


def save_compressed_image(path, frame, target_size_kb, target_quality):
    target_bytes = target_size_kb * 1024
    image = frame
    while True:
        low, high = 1, target_quality
        best = None
        smallest_size = None
        while low <= high:
            quality = (low + high) // 2
            ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
            if not ok:
                raise RuntimeError(f"Failed to encode violation image: {path}")
            if quality == 1:
                smallest_size = encoded.nbytes
            if encoded.nbytes <= target_bytes:
                best = encoded
                low = quality + 1
            else:
                high = quality - 1
        if best is not None:
            with open(path, "wb") as image_file:
                image_file.write(best.tobytes())
            return
        height, width = image.shape[:2]
        if width == 1 and height == 1:
            raise RuntimeError(f"Cannot compress image within {target_size_kb} KB: {path}")
        scale = min(0.9, (target_bytes / smallest_size) ** 0.5 * 0.9)
        new_width = max(1, int(width * scale))
        new_height = max(1, int(height * scale))
        image = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)


def compress_video_if_needed(path, target_size_kb, max_width, max_height):
    target_bytes = target_size_kb * 1024
    if os.path.getsize(path) <= target_bytes:
        return

    try:
        import imageio_ffmpeg
    except ImportError as error:
        raise RuntimeError("Video compression requires imageio-ffmpeg; install it with pip.") from error
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    capture = cv2.VideoCapture(path)
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Cannot open violation video for compression: {path}")
        fps = capture.get(cv2.CAP_PROP_FPS)
        count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    finally:
        capture.release()
    if fps <= 0 or count <= 0 or width < 2 or height < 2:
        raise RuntimeError(f"Invalid video properties for compression: {path}")

    duration = count / fps
    scale = min(1.0, max_width / width, max_height / height)
    width = max(2, int(width * scale) // 2 * 2)
    height = max(2, int(height * scale) // 2 * 2)
    bitrate = max(1000, int((target_bytes - 32768) * 8 / duration * 0.95))
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(path))) as workdir:
        output = os.path.join(workdir, "compressed.mp4")
        passlog = os.path.join(workdir, "ffmpeg-pass")
        for _ in range(3):
            common = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", path,
                "-an", "-vf", f"scale={width}:{height}", "-c:v", "libx264",
                "-preset", "fast", "-threads", "2", "-b:v", str(bitrate),
                "-passlogfile", passlog,
            ]
            for pass_number, destination in ((1, os.devnull), (2, output)):
                command = common + ["-pass", str(pass_number)]
                if pass_number == 1:
                    command += ["-f", "null"]
                else:
                    command += ["-movflags", "+faststart"]
                command.append(destination)
                try:
                    subprocess.run(
                        command, check=True, stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE, timeout=180, creationflags=flags,
                    )
                except (OSError, subprocess.SubprocessError) as error:
                    detail = getattr(error, "stderr", b"")
                    if isinstance(detail, bytes):
                        detail = detail.decode("utf-8", errors="replace")
                    raise RuntimeError(f"FFmpeg failed to compress {path}: {detail or error}") from error
            size = os.path.getsize(output)
            if size <= target_bytes:
                os.replace(output, path)
                logging.info("Compressed violation video to %s bytes: %s", size, path)
                return
            bitrate = max(1000, int(bitrate * target_bytes / size * 0.9))
    raise RuntimeError(f"Cannot compress violation video within {target_size_kb} KB: {path}")
