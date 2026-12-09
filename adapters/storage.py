"""Object storage port for photos and voice clips. Objects are AES-GCM encrypted
before they leave the process (field-level encryption extends to blobs).

LocalStorage writes under SANGAMA_STORAGE_DIR (dev); GcsStorage uses the GCS JSON
API with a bearer token from the metadata server (Cloud Run / GKE workload identity).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import httpx

from adapters.http import request
from common import crypto

KEY_RE = re.compile(r"^[a-z0-9][a-z0-9/_\-.]{0,200}$")


def _check(key: str) -> str:
    if not KEY_RE.match(key) or ".." in key:
        raise ValueError("invalid storage key")
    return key


class StoragePort(Protocol):
    def put(self, key: str, data: bytes, content_type: str) -> str: ...
    def get(self, key: str) -> bytes: ...
    def delete(self, key: str) -> None: ...


@dataclass
class MemoryStorage:
    objects: dict[str, bytes] = field(default_factory=dict)

    def put(self, key: str, data: bytes, content_type: str) -> str:
        self.objects[_check(key)] = crypto.encrypt_bytes(data, aad=key.encode()).encode()
        return key

    def get(self, key: str) -> bytes:
        return crypto.decrypt_bytes(self.objects[_check(key)].decode(), aad=key.encode())

    def delete(self, key: str) -> None:
        self.objects.pop(_check(key), None)


class LocalStorage:
    def __init__(self, root: str):
        self.root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        p = (self.root / _check(key)).resolve()
        if self.root not in p.parents:
            raise ValueError("path escapes storage root")
        return p

    def put(self, key: str, data: bytes, content_type: str) -> str:
        p = self._path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(crypto.encrypt_bytes(data, aad=key.encode()).encode())
        return key

    def get(self, key: str) -> bytes:
        return crypto.decrypt_bytes(self._path(key).read_bytes().decode(), aad=key.encode())

    def delete(self, key: str) -> None:
        p = self._path(key)
        if p.exists():
            os.remove(p)


class GcsStorage:
    META = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"

    def __init__(self, bucket: str, client: httpx.Client | None = None, token: str | None = None):
        self.bucket, self.client, self._token = bucket, client, token

    def _auth(self) -> dict:
        if self._token is None:
            r = request("gcs-meta", "GET", self.META, client=self.client, headers={"Metadata-Flavor": "Google"})
            self._token = r.json()["access_token"]
        return {"Authorization": f"Bearer {self._token}"}

    def put(self, key: str, data: bytes, content_type: str) -> str:
        blob = crypto.encrypt_bytes(data, aad=key.encode()).encode()
        request("gcs", "POST", f"https://storage.googleapis.com/upload/storage/v1/b/{self.bucket}/o",
                client=self.client, params={"uploadType": "media", "name": _check(key)},
                headers={**self._auth(), "Content-Type": "application/octet-stream"}, content=blob)
        return key

    def get(self, key: str) -> bytes:
        from urllib.parse import quote

        r = request("gcs", "GET", f"https://storage.googleapis.com/storage/v1/b/{self.bucket}/o/{quote(_check(key), safe='')}",
                    client=self.client, params={"alt": "media"}, headers=self._auth())
        return crypto.decrypt_bytes(r.content.decode(), aad=key.encode())

    def delete(self, key: str) -> None:
        from urllib.parse import quote

        request("gcs", "DELETE", f"https://storage.googleapis.com/storage/v1/b/{self.bucket}/o/{quote(_check(key), safe='')}",
                client=self.client, headers=self._auth())
