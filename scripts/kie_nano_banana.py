#!/usr/bin/env python3
import argparse
import base64
import json
import mimetypes
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

CREATE_BASE_URL = "https://api.kie.ai"
UPLOAD_BASE_URL = "https://kieai.redpandaai.co"
MODEL_NAME = "nano-banana-2"
DEFAULT_POLL_INTERVAL = 5
DEFAULT_TIMEOUT_SECONDS = 300
ALLOWED_ASPECT_RATIOS = {
    "auto", "1:1", "1:4", "16:9", "1:8", "21:9", "2:3", "3:2", "3:4", "4:1", "4:3", "4:5", "5:4", "8:1", "9:16"
}
ALLOWED_OUTPUT_FORMATS = {"jpg", "png"}
ALLOWED_RESOLUTIONS = {"1K", "2K", "4K"}


class KieApiError(RuntimeError):
    pass


def _requests_module():
    try:
        import requests  # type: ignore
    except ImportError as exc:
        raise KieApiError("Missing dependency: requests. Install it in the runtime environment before using this script.") from exc
    return requests


class KieNanoBananaClient:
    def __init__(self, api_key: Optional[str] = None, timeout: int = 120):
        self.api_key = api_key or os.environ.get("KIE_API_KEY")
        if not self.api_key:
            raise KieApiError("KIE_API_KEY is not set.")
        self.timeout = timeout
        self.create_headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        self.upload_headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

    def _raise_for_api_error(self, response: Any, payload: Optional[Dict[str, Any]] = None) -> None:
        if response.ok:
            return
        text = response.text.strip()
        if payload is None:
            try:
                payload = response.json()
            except Exception:
                payload = None
        if payload:
            message = payload.get("msg") or payload.get("message") or text
        else:
            message = text or response.reason
        raise KieApiError(f"HTTP {response.status_code}: {message}")

    def _post_json(self, url: str, payload: Dict[str, Any], headers: Dict[str, str]) -> Dict[str, Any]:
        requests = _requests_module()
        response = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
        data = response.json() if response.content else {}
        self._raise_for_api_error(response, data)
        return data

    def upload_file(self, file_path: str, upload_path: str = "images", file_name: Optional[str] = None) -> Dict[str, Any]:
        path = Path(file_path)
        if not path.is_file():
            raise KieApiError(f"Local file does not exist: {file_path}")
        requests = _requests_module()
        with path.open("rb") as handle:
            files = {"file": (file_name or path.name, handle)}
            data = {"uploadPath": upload_path}
            if file_name:
                data["fileName"] = file_name
            response = requests.post(
                f"{UPLOAD_BASE_URL}/api/file-stream-upload",
                headers=self.upload_headers,
                files=files,
                data=data,
                timeout=self.timeout,
            )
        payload = response.json() if response.content else {}
        self._raise_for_api_error(response, payload)
        if payload.get("code") != 200 or not payload.get("data", {}).get("fileUrl"):
            raise KieApiError(f"Upload failed: {json.dumps(payload, ensure_ascii=False)}")
        return payload

    def upload_url(self, file_url: str, upload_path: str = "images", file_name: Optional[str] = None) -> Dict[str, Any]:
        payload = {"fileUrl": file_url, "uploadPath": upload_path}
        if file_name:
            payload["fileName"] = file_name
        result = self._post_json(
            f"{UPLOAD_BASE_URL}/api/file-url-upload",
            payload,
            {**self.upload_headers, "Content-Type": "application/json"},
        )
        if result.get("code") != 200 or not result.get("data", {}).get("fileUrl"):
            raise KieApiError(f"URL upload failed: {json.dumps(result, ensure_ascii=False)}")
        return result

    def upload_base64(self, file_path: str, upload_path: str = "images", file_name: Optional[str] = None) -> Dict[str, Any]:
        path = Path(file_path)
        if not path.is_file():
            raise KieApiError(f"Local file does not exist: {file_path}")
        mime_type, _ = mimetypes.guess_type(path.name)
        mime_type = mime_type or "application/octet-stream"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        payload = {
            "base64Data": f"data:{mime_type};base64,{encoded}",
            "uploadPath": upload_path,
        }
        if file_name:
            payload["fileName"] = file_name
        result = self._post_json(
            f"{UPLOAD_BASE_URL}/api/file-base64-upload",
            payload,
            {**self.upload_headers, "Content-Type": "application/json"},
        )
        if result.get("code") != 200 or not result.get("data", {}).get("fileUrl"):
            raise KieApiError(f"Base64 upload failed: {json.dumps(result, ensure_ascii=False)}")
        return result

    def create_task(
        self,
        prompt: str,
        aspect_ratio: str = "auto",
        resolution: str = "1K",
        output_format: str = "jpg",
        image_urls: Optional[List[str]] = None,
        callback_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        if aspect_ratio not in ALLOWED_ASPECT_RATIOS:
            raise KieApiError(f"Invalid aspect_ratio: {aspect_ratio}")
        if resolution not in ALLOWED_RESOLUTIONS:
            raise KieApiError(f"Invalid resolution: {resolution}")
        if output_format not in ALLOWED_OUTPUT_FORMATS:
            raise KieApiError(f"Invalid output_format: {output_format}")
        body: Dict[str, Any] = {
            "model": MODEL_NAME,
            "input": {
                "prompt": prompt,
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
                "output_format": output_format,
                "image_input": image_urls or [],
            },
        }
        if callback_url:
            body["callBackUrl"] = callback_url
        result = self._post_json(f"{CREATE_BASE_URL}/api/v1/jobs/createTask", body, self.create_headers)
        if result.get("code") != 200 or not result.get("data", {}).get("taskId"):
            raise KieApiError(f"Create task failed: {json.dumps(result, ensure_ascii=False)}")
        return result

    def get_task(self, task_id: str) -> Dict[str, Any]:
        requests = _requests_module()
        response = requests.get(
            f"{CREATE_BASE_URL}/api/v1/jobs/recordInfo",
            headers={"Authorization": f"Bearer {self.api_key}"},
            params={"taskId": task_id},
            timeout=self.timeout,
        )
        payload = response.json() if response.content else {}
        self._raise_for_api_error(response, payload)
        if payload.get("code") != 200 or "data" not in payload:
            raise KieApiError(f"Query task failed: {json.dumps(payload, ensure_ascii=False)}")
        return payload

    def poll_task(self, task_id: str, interval: int = DEFAULT_POLL_INTERVAL, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS) -> Dict[str, Any]:
        attempts = max(1, timeout_seconds // interval)
        last_payload: Optional[Dict[str, Any]] = None
        for _ in range(attempts):
            payload = self.get_task(task_id)
            last_payload = payload
            data = payload.get("data", {})
            state = data.get("state")
            if state == "success":
                result_json = data.get("resultJson") or "{}"
                try:
                    parsed = json.loads(result_json)
                except json.JSONDecodeError as exc:
                    raise KieApiError(f"Task succeeded but resultJson is invalid JSON: {result_json}") from exc
                data["parsedResult"] = parsed
                payload["data"] = data
                return payload
            if state == "fail":
                raise KieApiError(f"Task failed [{data.get('failCode', '')}]: {data.get('failMsg', 'Unknown error')}")
            time.sleep(interval)
        raise KieApiError(f"Task did not finish within {timeout_seconds} seconds. Last payload: {json.dumps(last_payload or {}, ensure_ascii=False)}")


def dump_json(data: Dict[str, Any]) -> None:
    json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def cmd_upload(args: argparse.Namespace) -> int:
    client = KieNanoBananaClient(api_key=args.api_key, timeout=args.http_timeout)
    if args.mode == "stream":
        result = client.upload_file(args.source, upload_path=args.upload_path, file_name=args.file_name)
    elif args.mode == "url":
        result = client.upload_url(args.source, upload_path=args.upload_path, file_name=args.file_name)
    else:
        result = client.upload_base64(args.source, upload_path=args.upload_path, file_name=args.file_name)
    dump_json(result)
    return 0


def cmd_create(args: argparse.Namespace) -> int:
    client = KieNanoBananaClient(api_key=args.api_key, timeout=args.http_timeout)
    result = client.create_task(
        prompt=args.prompt,
        aspect_ratio=args.aspect_ratio,
        resolution=args.resolution,
        output_format=args.output_format,
        image_urls=args.image_url or [],
        callback_url=args.callback_url,
    )
    dump_json(result)
    return 0


def cmd_poll(args: argparse.Namespace) -> int:
    client = KieNanoBananaClient(api_key=args.api_key, timeout=args.http_timeout)
    result = client.poll_task(task_id=args.task_id, interval=args.interval, timeout_seconds=args.timeout_seconds)
    dump_json(result)
    return 0


def normalize_reference(ref: str) -> str:
    if ref.startswith("http://") or ref.startswith("https://"):
        return ref
    return ref


def cmd_run(args: argparse.Namespace) -> int:
    client = KieNanoBananaClient(api_key=args.api_key, timeout=args.http_timeout)
    image_urls: List[str] = []
    for ref in args.reference or []:
        normalized = normalize_reference(ref)
        if normalized.startswith("http://") or normalized.startswith("https://"):
            upload = client.upload_url(normalized, upload_path=args.upload_path)
        else:
            upload = client.upload_file(normalized, upload_path=args.upload_path)
        image_urls.append(upload["data"]["fileUrl"])
    created = client.create_task(
        prompt=args.prompt,
        aspect_ratio=args.aspect_ratio,
        resolution=args.resolution,
        output_format=args.output_format,
        image_urls=image_urls,
        callback_url=args.callback_url,
    )
    task_id = created["data"]["taskId"]
    result = client.poll_task(task_id=task_id, interval=args.interval, timeout_seconds=args.timeout_seconds)
    data = result.get("data", {})
    parsed = data.get("parsedResult", {})
    payload = {
        "taskId": task_id,
        "state": data.get("state"),
        "firstResultUrl": (parsed.get("resultUrls") or [None])[0],
        "resultUrls": parsed.get("resultUrls") or [],
        "uploadedReferenceUrls": image_urls,
        "raw": result,
    }
    dump_json(payload)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Upload inputs and run Kie nano-banana-2 generation tasks.")
    parser.add_argument("--api-key", help="Override KIE_API_KEY for this invocation.")
    parser.add_argument("--http-timeout", type=int, default=120, help="HTTP timeout in seconds for each request.")
    sub = parser.add_subparsers(dest="command", required=True)

    upload = sub.add_parser("upload", help="Upload a local file, base64 file, or URL to Kie file storage.")
    upload.add_argument("source", help="Local file path or remote URL, depending on mode.")
    upload.add_argument("--mode", choices=["stream", "url", "base64"], default="stream")
    upload.add_argument("--upload-path", default="images")
    upload.add_argument("--file-name")
    upload.set_defaults(func=cmd_upload)

    create = sub.add_parser("create", help="Create a nano-banana-2 task from prompt and optional uploaded image URLs.")
    create.add_argument("--prompt", required=True)
    create.add_argument("--aspect-ratio", default="auto", choices=sorted(ALLOWED_ASPECT_RATIOS))
    create.add_argument("--resolution", default="1K", choices=sorted(ALLOWED_RESOLUTIONS))
    create.add_argument("--output-format", default="jpg", choices=sorted(ALLOWED_OUTPUT_FORMATS))
    create.add_argument("--image-url", action="append", help="Repeat for each already-uploaded reference image URL.")
    create.add_argument("--callback-url")
    create.set_defaults(func=cmd_create)

    poll = sub.add_parser("poll", help="Poll a task until success or failure.")
    poll.add_argument("task_id")
    poll.add_argument("--interval", type=int, default=DEFAULT_POLL_INTERVAL)
    poll.add_argument("--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    poll.set_defaults(func=cmd_poll)

    run = sub.add_parser("run", help="Upload references if needed, create task, and poll for the final result.")
    run.add_argument("--prompt", required=True)
    run.add_argument("--reference", action="append", help="Repeat for each local path or public URL reference image.")
    run.add_argument("--upload-path", default="images")
    run.add_argument("--aspect-ratio", default="auto", choices=sorted(ALLOWED_ASPECT_RATIOS))
    run.add_argument("--resolution", default="1K", choices=sorted(ALLOWED_RESOLUTIONS))
    run.add_argument("--output-format", default="jpg", choices=sorted(ALLOWED_OUTPUT_FORMATS))
    run.add_argument("--callback-url")
    run.add_argument("--interval", type=int, default=DEFAULT_POLL_INTERVAL)
    run.add_argument("--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    run.set_defaults(func=cmd_run)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except KieApiError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
