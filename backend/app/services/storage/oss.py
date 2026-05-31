import oss2

from app.config import settings


class OSSStorage:
    def _get_bucket(self) -> oss2.Bucket:
        auth = oss2.Auth(settings.oss_access_key_id, settings.oss_access_key_secret)
        return oss2.Bucket(auth, settings.oss_endpoint, settings.oss_bucket)

    def upload_bytes(self, data: bytes, key: str, content_type: str) -> str:
        bucket = self._get_bucket()
        bucket.put_object(key, data, headers={"Content-Type": content_type})
        return key

    def download_bytes(self, key: str) -> bytes:
        bucket = self._get_bucket()
        return bucket.get_object(key).read()

    def delete(self, key: str) -> None:
        bucket = self._get_bucket()
        bucket.delete_object(key)

    def signed_url(self, key: str, expires: int = 3600) -> str:
        bucket = self._get_bucket()
        return bucket.sign_url("GET", key, expires)
