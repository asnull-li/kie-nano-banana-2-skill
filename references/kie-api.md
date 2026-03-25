# Kie Nano Banana 2 API Reference

## Authentication

- Environment variable: `KIE_API_KEY`
- Header: `Authorization: Bearer <KIE_API_KEY>`

## Create generation task

- Base URL: `https://api.kie.ai`
- Endpoint: `POST /api/v1/jobs/createTask`
- Required body:

```json
{
  "model": "nano-banana-2",
  "input": {
    "prompt": "..."
  }
}
```

### Supported input fields

- `prompt` (required)
- `aspect_ratio`: `auto`, `1:1`, `1:4`, `16:9`, `1:8`, `21:9`, `2:3`, `3:2`, `3:4`, `4:1`, `4:3`, `4:5`, `5:4`, `8:1`, `9:16`
- `image_input`: array of up to 14 image URLs
- `output_format`: `jpg` or `png`
- `resolution`: `1K`, `2K`, `4K`

### Success response

```json
{
  "code": 200,
  "msg": "success",
  "data": {
    "taskId": "task_nano-banana-2_1765178625768"
  }
}
```

## Query task result

- Base URL: `https://api.kie.ai`
- Endpoint: `GET /api/v1/jobs/recordInfo?taskId=<taskId>`

### Task states

- `waiting`
- `queuing`
- `generating`
- `success`
- `fail`

### Success payload notes

When `state` is `success`, parse `data.resultJson` as JSON. For image generation, expect:

```json
{
  "resultUrls": ["https://example.com/generated-content.jpg"]
}
```

### Failure payload notes

When `state` is `fail`, inspect:

- `data.failCode`
- `data.failMsg`

## File upload APIs

- Base URL: `https://kieai.redpandaai.co`

### Stream upload (preferred for local files)

- Endpoint: `POST /api/file-stream-upload`
- Content type: `multipart/form-data`
- Fields:
  - `file`: local file content
  - `uploadPath`: optional logical path such as `images`
  - `fileName`: optional target file name

### URL upload

- Endpoint: `POST /api/file-url-upload`
- Content type: `application/json`
- Body:

```json
{
  "fileUrl": "https://example.com/sample-image.jpg",
  "uploadPath": "images",
  "fileName": "my-image.jpg"
}
```

### Base64 upload

- Endpoint: `POST /api/file-base64-upload`
- Content type: `application/json`
- Body:

```json
{
  "base64Data": "data:image/png;base64,...",
  "uploadPath": "images",
  "fileName": "base64-image.png"
}
```

### Upload success response

```json
{
  "success": true,
  "code": 200,
  "msg": "文件上传成功",
  "data": {
    "fileId": "file_abc123456",
    "fileName": "my-image.jpg",
    "originalName": "sample-image.jpg",
    "fileSize": 245760,
    "mimeType": "image/jpeg",
    "uploadPath": "images",
    "fileUrl": "https://kieai.redpandaai.co/files/images/my-image.jpg",
    "downloadUrl": "https://kieai.redpandaai.co/download/file_abc123456",
    "uploadTime": "2025-01-15T10:30:00Z",
    "expiresAt": "2025-01-18T10:30:00Z"
  }
}
```

## Operational choices for this skill

- Poll every 5 seconds.
- Stop after 5 minutes (60 attempts).
- Return both the first result URL and the full `resultUrls` array when available.
- Expect only one generated output image, but keep array parsing for compatibility.
- Uploaded reference images are temporary and expire after 3 days.
- Generated result URLs may expire quickly; download or relay them promptly.
