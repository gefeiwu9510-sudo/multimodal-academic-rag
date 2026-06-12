from app.config import settings
from app.services.storage.local import LocalStorage
from app.services.storage.oss import OSSStorage


def get_storage():
    if (
        settings.oss_access_key_id
        and settings.oss_access_key_secret
        and settings.oss_endpoint
        and settings.oss_bucket
    ):
        return OSSStorage()
    return LocalStorage()
