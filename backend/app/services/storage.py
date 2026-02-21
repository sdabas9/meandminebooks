import io
import uuid

import boto3

from app.config import settings


class StorageService:
    def __init__(self):
        self.s3 = boto3.client(
            "s3",
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            region_name=settings.aws_region,
        )
        self.bucket = settings.s3_bucket

    async def upload_file(
        self,
        file_content: bytes,
        filename: str,
        content_type: str,
        folder: str = "uploads",
    ) -> str:
        ext = filename.rsplit(".", 1)[-1] if "." in filename else "jpg"
        key = f"{folder}/{uuid.uuid4()}.{ext}"
        self.s3.upload_fileobj(
            io.BytesIO(file_content),
            self.bucket,
            key,
            ExtraArgs={"ContentType": content_type},
        )
        return f"https://{self.bucket}.s3.{settings.aws_region}.amazonaws.com/{key}"

    async def download_file(self, url: str) -> bytes:
        key = url.split(f"{self.bucket}.s3.{settings.aws_region}.amazonaws.com/")[-1]
        response = self.s3.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()
