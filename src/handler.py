import io
import logging
import os
from urllib.parse import unquote_plus

from PIL import Image, ImageOps

logger = logging.getLogger()
logger.setLevel(logging.INFO)

SIZE = (128, 128)
MAX_BYTES = 10 * 1024 * 1024
FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}


def resize_image(data, fmt):
    """Return the image centre-cropped and resized to SIZE."""
    with Image.open(io.BytesIO(data)) as img:
        img = ImageOps.exif_transpose(img)
        img = img.convert("RGB" if fmt == "JPEG" else "RGBA")
        img = ImageOps.fit(img, SIZE, Image.LANCZOS)
        out = io.BytesIO()
        img.save(out, format=fmt)
        return out.getvalue()


def process(s3, bucket, key, output_bucket):
    fmt = FORMATS.get(os.path.splitext(key)[1].lower())
    if fmt is None:
        logger.warning("Skipped unsupported file: %s", key)
        return None

    obj = s3.get_object(Bucket=bucket, Key=key)
    if obj["ContentLength"] > MAX_BYTES:
        logger.warning("Skipped large file: %s", key)
        return None

    result = resize_image(obj["Body"].read(), fmt)
    new_key = f"resized/{key}"
    s3.put_object(Bucket=output_bucket, Key=new_key, Body=result,
                  ContentType=f"image/{fmt.lower()}")
    logger.info("Created s3://%s/%s", output_bucket, new_key)
    return new_key


def lambda_handler(event, context):
    import boto3

    s3 = boto3.client("s3")
    output_bucket = os.environ["OUTPUT_BUCKET"]
    created = []
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])
        new_key = process(s3, bucket, key, output_bucket)
        if new_key:
            created.append(new_key)
    return {"created": created}
