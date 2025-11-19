"""HTTP client for the ByteDance generation APIs."""

from __future__ import annotations

import base64
import mimetypes
from pathlib import Path
from typing import Any, Dict, Iterable, List, MutableMapping, Optional, Tuple

import requests

from .config import ServiceConfig

DEFAULT_TIMEOUT = 60


class ByteDanceClient:
    """Minimal wrapper around the ByteDance Seedream/Seedance endpoints."""

    def __init__(self, config: ServiceConfig, timeout: int = DEFAULT_TIMEOUT) -> None:
        self._config = config
        self._timeout = timeout

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def generate_seedream_image(
        self,
        prompt: str,
        *,
        negative_prompt: str | None = None,
        aspect_ratio: str | None = None,
        cfg_scale: float | None = None,
        steps: int | None = None,
        seed: int | None = None,
        extras: Optional[Dict[str, Any]] = None,
        output_dir: Path = Path("outputs"),
        filename_prefix: str = "seedream",
    ) -> Tuple[List[Path], List[str], Dict[str, Any]]:
        """Generate an image using the Seedream 4.0 model."""

        endpoint = self._config.require_endpoint("seedream_endpoint")
        payload: Dict[str, Any] = {"prompt": prompt}
        if negative_prompt:
            payload["negative_prompt"] = negative_prompt
        if aspect_ratio:
            payload["aspect_ratio"] = aspect_ratio
        if cfg_scale is not None:
            payload["cfg_scale"] = cfg_scale
        if steps is not None:
            payload["steps"] = steps
        if seed is not None:
            payload["seed"] = seed
        if extras:
            payload.update(extras)

        response = self._post_json(endpoint, payload)
        return self._materialise_artifacts(response, output_dir, filename_prefix, default_extension="png")

    def generate_seedance_video(
        self,
        prompt: str,
        *,
        model: str = "pro",
        duration: float | None = None,
        resolution: str | None = None,
        extras: Optional[Dict[str, Any]] = None,
        output_dir: Path = Path("outputs"),
        filename_prefix: str = "seedance",
    ) -> Tuple[List[Path], List[str], Dict[str, Any]]:
        """Generate a text-to-video clip using Seedance."""

        endpoint_field = {
            "pro": "seedance_pro_endpoint",
            "fast": "seedance_fast_endpoint",
        }.get(model)
        if not endpoint_field:
            raise ValueError("model must be either 'pro' or 'fast'")

        endpoint = self._config.require_endpoint(endpoint_field)
        payload: Dict[str, Any] = {"prompt": prompt, "model": model}
        if duration is not None:
            payload["duration"] = duration
        if resolution:
            payload["resolution"] = resolution
        if extras:
            payload.update(extras)

        response = self._post_json(endpoint, payload)
        return self._materialise_artifacts(response, output_dir, filename_prefix, default_extension="mp4")

    def generate_seedance_image_to_video(
        self,
        image_path: Path,
        *,
        prompt: Optional[str] = None,
        duration: float | None = None,
        extras: Optional[Dict[str, Any]] = None,
        output_dir: Path = Path("outputs"),
        filename_prefix: str = "seedance-i2v",
    ) -> Tuple[List[Path], List[str], Dict[str, Any]]:
        """Animate an image into a short video using Seedance Lite I2V."""

        endpoint = self._config.require_endpoint("seedance_lite_i2v_endpoint")
        payload: Dict[str, Any] = {}
        if prompt:
            payload["prompt"] = prompt
        if duration is not None:
            payload["duration"] = duration
        if extras:
            payload.update(extras)

        response = self._post_multipart(endpoint, image_path, payload)
        return self._materialise_artifacts(response, output_dir, filename_prefix, default_extension="mp4")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _post_json(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        headers = self._build_headers()
        response = requests.post(endpoint, headers=headers, json=payload, timeout=self._timeout)
        response.raise_for_status()
        return response.json()

    def _post_multipart(self, endpoint: str, image_path: Path, payload: Dict[str, Any]) -> Dict[str, Any]:
        headers = self._build_headers(with_json=False)
        mime, _ = mimetypes.guess_type(image_path.name)
        files = {
            "image": (
                image_path.name,
                image_path.read_bytes(),
                mime or "application/octet-stream",
            )
        }
        response = requests.post(endpoint, headers=headers, data=payload, files=files, timeout=self._timeout)
        response.raise_for_status()
        return response.json()

    def _build_headers(self, *, with_json: bool = True) -> Dict[str, str]:
        api_key = self._config.require_api_key()
        headers = {
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "ByteDanceSeedanceCLI/1.0",
        }
        if with_json:
            headers["Content-Type"] = "application/json"
            headers["Accept"] = "application/json"
        return headers

    def _materialise_artifacts(
        self,
        response: Dict[str, Any],
        output_dir: Path,
        filename_prefix: str,
        *,
        default_extension: str,
    ) -> Tuple[List[Path], List[str], Dict[str, Any]]:
        """Attempt to write any artifacts contained in the response to disk."""

        output_dir.mkdir(parents=True, exist_ok=True)
        saved_files: List[Path] = []
        remote_urls: List[str] = []

        candidates: Iterable[Any] = self._extract_candidates(response)
        for index, candidate in enumerate(candidates, start=1):
            handled = False
            if isinstance(candidate, MutableMapping):
                # Base64 encoded payload.
                for key in ("b64_json", "base64", "content", "image_base64", "video_base64"):
                    if key in candidate and isinstance(candidate[key], str):
                        data = base64.b64decode(candidate[key])
                        extension = self._guess_extension(candidate, default_extension)
                        filename = f"{filename_prefix}-{index}.{extension}"
                        path = output_dir / filename
                        path.write_bytes(data)
                        saved_files.append(path)
                        handled = True
                        break

                if not handled:
                    # Remote URL fallback.
                    for key in ("url", "download_url", "video_url", "image_url"):
                        value = candidate.get(key)
                        if isinstance(value, str):
                            remote_urls.append(value)
                            handled = True
                            break

            if not handled and isinstance(candidate, str) and candidate.startswith("http"):
                remote_urls.append(candidate)

        return saved_files, remote_urls, response

    def _extract_candidates(self, response: Dict[str, Any]) -> Iterable[Any]:
        """Extract plausible artifact containers from the response."""

        for key in ("data", "result", "results", "output", "artifacts"):
            value = response.get(key)
            if value is None:
                continue
            if isinstance(value, list):
                yield from value
            else:
                yield value

        # Some APIs return urls at the top level.
        for key in ("url", "video_url", "image_url", "download_url"):
            value = response.get(key)
            if isinstance(value, str):
                yield value

    def _guess_extension(self, candidate: MutableMapping[str, Any], default_extension: str) -> str:
        """Infer an extension from the candidate metadata, falling back to default."""

        mime_type = None
        for key in ("mime", "mime_type", "content_type", "type"):
            value = candidate.get(key)
            if isinstance(value, str) and "/" in value:
                mime_type = value
                break

        if mime_type:
            guessed = mimetypes.guess_extension(mime_type)
            if guessed:
                return guessed.lstrip(".")

        return default_extension
