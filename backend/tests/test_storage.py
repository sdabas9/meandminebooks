import pytest
from unittest.mock import MagicMock, patch

from app.services.storage import StorageService


@pytest.mark.asyncio
async def test_upload_file():
    mock_s3 = MagicMock()
    mock_s3.upload_fileobj = MagicMock()

    with patch("app.services.storage.boto3") as mock_boto:
        mock_boto.client.return_value = mock_s3
        service = StorageService()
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
async def test_download_file():
    mock_body = MagicMock()
    mock_body.read.return_value = b"image data"

    mock_s3 = MagicMock()
    mock_s3.get_object.return_value = {"Body": mock_body}

    with patch("app.services.storage.boto3") as mock_boto:
        mock_boto.client.return_value = mock_s3
        service = StorageService()
        data = await service.download_file(
            "https://meandminebooks.s3.us-east-1.amazonaws.com/photos/test.jpg"
        )

    assert data == b"image data"
    mock_s3.get_object.assert_called_once()
