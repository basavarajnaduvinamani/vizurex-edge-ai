"""Camera interface, with a local file fixture for offline tests."""

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Protocol


class CameraUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class Frame:
    jpeg: bytes
    serial: str
    exposure: float
    white_balance: float
    focus: float
    fps: float


class Camera(Protocol):
    def capture(self) -> Frame: ...


CAMERA_LOCK = Lock()


class OpenCvCamera:
    def __init__(self, index: int, serial: str, exposure: float, white_balance: float, focus: float):
        self.index, self.serial = index, serial
        self.exposure, self.white_balance, self.focus = exposure, white_balance, focus

    @contextmanager
    def _device(self):
        import cv2

        with CAMERA_LOCK:
            device = cv2.VideoCapture(self.index)
            try:
                if not device.isOpened():
                    raise CameraUnavailable("Camera unplugged. Lots continue by hand.")
                yield cv2, device
            finally:
                device.release()

    def capture(self) -> Frame:
        with self._device() as (cv2, camera):
            controls = (
                (cv2.CAP_PROP_AUTO_EXPOSURE, 0.25),
                (cv2.CAP_PROP_AUTO_WB, 0),
                (cv2.CAP_PROP_AUTOFOCUS, 0),
                (cv2.CAP_PROP_EXPOSURE, self.exposure),
                (cv2.CAP_PROP_WB_TEMPERATURE, self.white_balance),
                (cv2.CAP_PROP_FOCUS, self.focus),
            )
            configured = [camera.set(key, value) for key, value in controls]
            if not all(configured):
                raise CameraUnavailable("The camera did not confirm its locked controls. Check by hand.")
            actual = [round(camera.get(key), 4) for key, _ in controls]
            if any(abs(value - expected) > 0.01 for value, (_, expected) in zip(actual[:3], controls[:3])):
                raise CameraUnavailable("Automatic camera controls are still active. Check by hand.")
            ok, pixels = camera.read()
            if not ok:
                raise CameraUnavailable("Camera unplugged. Lots continue by hand.")
            encoded, jpeg = cv2.imencode(".jpg", pixels)
            if not encoded:
                raise CameraUnavailable("The camera did not return a readable frame.")
            return Frame(jpeg.tobytes(), self.serial, *actual[3:], float(camera.get(cv2.CAP_PROP_FPS)))


class FakeCamera:
    def __init__(self, folder: Path, *, unplugged: bool = False):
        self.files = iter(sorted(folder.glob("*.jpg")))
        self.unplugged = unplugged

    def capture(self) -> Frame:
        path = next(self.files, None)
        if self.unplugged or path is None:
            raise CameraUnavailable("Camera unplugged. Lots continue by hand.")
        return Frame(path.read_bytes(), "sample-camera", -5, 4500, 25, 30)


def safe_capture(camera: Camera) -> tuple[Frame | None, str]:
    try:
        return camera.capture(), ""
    except CameraUnavailable as error:
        return None, str(error)
    except ImportError:
        return None, "Camera unplugged. Lots continue by hand."
