"""Amazon S3 and S3-compatible object storage (MinIO, Wasabi, Scaleway, OVHcloud, Backblaze B2…)."""
from __future__ import annotations

from typing import ClassVar

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from modules.archives.storage import FieldSpec, StorageError, StorageProvider


class S3Provider(StorageProvider):
    name = "s3"
    label = "Amazon S3 / S3-compatible"
    fields: ClassVar[list[FieldSpec]] = [
        FieldSpec("bucket"),
        FieldSpec("region", required=False, default="eu-west-3"),
        FieldSpec("endpoint_url", required=False),          # blank = AWS; set for MinIO, Wasabi, Scaleway…
        FieldSpec("access_key_id"),
        FieldSpec("secret_access_key", secret=True, kind="password"),
        FieldSpec("prefix", required=False, default="omni/"),
        FieldSpec("server_side_encryption", required=False, default="AES256"),  # AES256 | aws:kms | blank
    ]

    def _client(self):
        if not hasattr(self, "_c"):
            self._c = boto3.client(
                "s3", region_name=self.opt("region") or None, endpoint_url=self.opt("endpoint_url") or None,
                aws_access_key_id=self.opt("access_key_id"), aws_secret_access_key=self.secret("secret_access_key"),
                config=Config(retries={"max_attempts": 3, "mode": "standard"}, connect_timeout=10, read_timeout=60))
        return self._c

    def _key(self, key: str) -> str:
        prefix = self.opt("prefix")
        return f"{prefix.rstrip('/')}/{key}" if prefix else key

    def _fail(self, action: str, e: Exception) -> StorageError:
        if isinstance(e, ClientError):
            err = e.response.get("Error", {})
            code, message = err.get("Code", "?"), err.get("Message", "")
            return StorageError(f"{self.label}: {action} failed ({code}) — {message}"[:300])
        return StorageError(f"{self.label}: {action} failed — {type(e).__name__}: {e}"[:300])

    def save(self, key, data, size, mime_type):
        object_key = self._key(key)
        extra = {"ContentType": mime_type}
        if sse := self.opt("server_side_encryption"):
            extra["ServerSideEncryption"] = sse
        try:
            self._client().upload_fileobj(data, self.opt("bucket"), object_key, ExtraArgs=extra)
        except (BotoCoreError, ClientError) as e:
            raise self._fail("upload", e) from e
        return object_key

    def open(self, ref):
        try:
            body = self._client().get_object(Bucket=self.opt("bucket"), Key=ref)["Body"]
        except (BotoCoreError, ClientError) as e:
            raise self._fail("download", e) from e
        try:
            yield from body.iter_chunks(256 * 1024)
        finally:
            body.close()

    def delete(self, ref):
        try:
            self._client().delete_object(Bucket=self.opt("bucket"), Key=ref)
        except (BotoCoreError, ClientError) as e:
            raise self._fail("delete", e) from e
