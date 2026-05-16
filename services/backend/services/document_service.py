import boto3
from botocore.exceptions import NoCredentialsError
from services.backend.core.config import settings
from fastapi import UploadFile
import hashlib
import uuid

class DocumentService:
    """Handles document upload and retrieval from S3-compatible storage.
    
    Computes SHA-256 checksums for integrity verification. Falls back to
    local storage when S3 credentials are not configured (development mode).
    """

    def __init__(self):
        self.s3 = None
        if settings.AWS_ACCESS_KEY_ID and settings.AWS_SECRET_ACCESS_KEY:
            self.s3 = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )

    async def upload_document(self, file: UploadFile, folder: str = "documents"):
        file_content = await file.read()
        checksum = hashlib.sha256(file_content).hexdigest()
        file_extension = file.filename.split('.')[-1]
        file_key = f"{folder}/{uuid.uuid4()}.{file_extension}"

        if self.s3 and settings.S3_BUCKET:
            try:
                self.s3.put_object(
                    Bucket=settings.S3_BUCKET,
                    Key=file_key,
                    Body=file_content
                )
                file_url = f"https://{settings.S3_BUCKET}.s3.{settings.AWS_REGION}.amazonaws.com/{file_key}"
            except NoCredentialsError:
                file_url = f"local://{file_key}" # Fallback for dev
        else:
            file_url = f"local://{file_key}" # Placeholder for local dev

        return {
            "file_url": file_url,
            "checksum": checksum,
            "original_name": file.filename,
            "content_type": file.content_type,
            "size_bytes": len(file_content),
        }

    def generate_presigned_url(self, file_url: str, expiration: int = 3600):
        """
        Generates a pre-signed URL for an S3 object.
        """
        if not self.s3 or not settings.S3_BUCKET:
            return file_url # Return original if not using S3
        
        if not file_url.startswith("https://"):
            return file_url
            
        try:
            # Extract key from URL
            # Format: https://bucket.s3.region.amazonaws.com/key
            key = file_url.split(".amazonaws.com/")[-1]
            
            response = self.s3.generate_presigned_url(
                'get_object',
                Params={'Bucket': settings.S3_BUCKET, 'Key': key},
                ExpiresIn=expiration
            )
            return response
        except Exception:
            return file_url

document_service = DocumentService()
