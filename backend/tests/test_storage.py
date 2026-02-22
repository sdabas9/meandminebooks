import os
import tempfile

import pytest
from unittest.mock import MagicMock, patch

from app.services.storage import LocalStorageService, S3StorageService, StorageService


@pytest.mark.asyncio
async def test_local_upload_and_download():
    with tempfile.TemporaryDirectory() as tmpdir:
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.storage_backend = "local"
            mock_settings.local_storage_path = tmpdir
            mock_settings.local_storage_url = "http://localhost:8000/files"

            service = LocalStorageService()
            url = await service.upload_file(
                file_content=b"fake image bytes",
                filename="kid.jpg",
                content_type="image/jpeg",
                folder="photos",
            )

        assert "photos/" in url
        assert url.endswith(".jpg")
        assert url.startswith("http://localhost:8000/files/")

        # Verify file was written to disk
        relative_path = url.replace("http://localhost:8000/files/", "")
        full_path = os.path.join(tmpdir, relative_path)
        assert os.path.exists(full_path)

        # Test download
        with patch("app.services.storage.settings") as mock_settings:
            mock_settings.local_storage_url = "http://localhost:8000/files"
            mock_settings.local_storage_path = tmpdir
            service = LocalStorageService()
            data = await service.download_file(url)

        assert data == b"fake image bytes"


@pytest.mark.asyncio
async def test_s3_upload():
    mock_s3 = MagicMock()
    mock_s3.upload_fileobj = MagicMock()

    with patch("app.services.storage.boto3") as mock_boto, \
         patch("app.services.storage.settings") as mock_settings:
        mock_settings.aws_access_key_id = "test"
        mock_settings.aws_secret_access_key = "test"
        mock_settings.aws_region = "us-east-1"
        mock_settings.s3_bucket = "meandminebooks"
        mock_boto.client.return_value = mock_s3

        service = S3StorageService()
        url = await service.upload_file(
            file_content=b"fake image bytes",
            filename="kid.jpg",
            content_type="image/jpeg",
            folder="photos",
        )

    assert "photos/" in url
    assert url.endswith(".jpg")
    mock_s3.upload_fileobj.assert_called_once()


@pytest.mark.asyncio
async def test_s3_download():
    mock_body = MagicMock()
    mock_body.read.return_value = b"image data"

    mock_s3 = MagicMock()
    mock_s3.get_object.return_value = {"Body": mock_body}

    with patch("app.services.storage.boto3") as mock_boto, \
         patch("app.services.storage.settings") as mock_settings:
        mock_settings.aws_access_key_id = "test"
        mock_settings.aws_secret_access_key = "test"
        mock_settings.aws_region = "us-east-1"
        mock_settings.s3_bucket = "meandminebooks"
        mock_boto.client.return_value = mock_s3

        service = S3StorageService()
        data = await service.download_file(
            "https://meandminebooks.s3.us-east-1.amazonaws.com/photos/test.jpg"
        )

    assert data == b"image data"
    mock_s3.get_object.assert_called_once()
