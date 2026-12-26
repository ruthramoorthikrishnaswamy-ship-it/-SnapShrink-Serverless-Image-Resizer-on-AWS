import io
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import handler  # noqa: E402


def make_image(fmt, size=(600, 400)):
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, format=fmt)
    return buf.getvalue()


class FakeS3:
    def __init__(self, data):
        self.data = data
        self.saved = {}

    def get_object(self, Bucket, Key):
        return {"ContentLength": len(self.data), "Body": io.BytesIO(self.data)}

    def put_object(self, Bucket, Key, Body, ContentType):
        self.saved[Key] = Body


def test_resize_is_128x128():
    for fmt in ("JPEG", "PNG"):
        out = handler.resize_image(make_image(fmt), fmt)
        assert Image.open(io.BytesIO(out)).size == (128, 128)


def test_process_saves_resized_copy():
    s3 = FakeS3(make_image("PNG"))
    assert handler.process(s3, "in", "cat.PNG", "out") == "resized/cat.PNG"
    assert "resized/cat.PNG" in s3.saved


def test_unsupported_file_is_skipped():
    s3 = FakeS3(b"hello")
    assert handler.process(s3, "in", "notes.txt", "out") is None
    assert s3.saved == {}


def test_large_file_is_skipped():
    s3 = FakeS3(b"x" * (handler.MAX_BYTES + 1))
    assert handler.process(s3, "in", "big.jpg", "out") is None
