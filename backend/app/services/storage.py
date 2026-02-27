import io
import os
import uuid

import boto3

from app.config import settings


class LocalStorageService:
    """Stores files on the local filesystem. For development only."""

    def __init__(self):
        self.base_path = os.path.abspath(settings.local_storage_path)
        os.makedirs(self.base_path, exist_ok=True)

    async def upload_file(
        self,
        file_content: bytes,
        filename: str,
        content_type: str,
        folder: str = "uploads",
    ) -> str:
        ext = filename.rsplit(".", 1)[-1] if "." in filename else "jpg"
        relative_path = f"{folder}/{uuid.uuid4()}.{ext}"
        full_path = os.path.join(self.base_path, relative_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "wb") as f:
            f.write(file_content)
        return f"{settings.local_storage_url}/{relative_path}"

    async def download_file(self, url: str) -> bytes:
        # Strip the base URL to get the relative path
        relative_path = url.replace(f"{settings.local_storage_url}/", "")
        full_path = os.path.join(self.base_path, relative_path)
        with open(full_path, "rb") as f:
            return f.read()


class S3StorageService:
    """Stores files in AWS S3. For production."""

    def __init__(self):
        kwargs = {"region_name": settings.aws_region}
        if settings.aws_access_key_id:
            kwargs["aws_access_key_id"] = settings.aws_access_key_id
            kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
        self.s3 = boto3.client("s3", **kwargs)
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


class StorageService:
    """Factory that delegates to the configured backend."""

    def __init__(self):
        if settings.storage_backend == "s3":
            self._impl = S3StorageService()
        else:
            self._impl = LocalStorageService()

    async def upload_file(self, **kwargs) -> str:
        return await self._impl.upload_file(**kwargs)

    async def download_file(self, url: str) -> bytes:
        return await self._impl.download_file(url)
