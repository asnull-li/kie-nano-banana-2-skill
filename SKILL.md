---
name: kie-nano-banana-2
description: Generate images through Kie's nano-banana-2 API, including text-to-image, image-to-image, and multi-reference image generation. Use when an agent needs to create or transform images with Kie, upload local reference images to Kie storage, submit generation jobs, poll task status, and return the final image URL.
metadata:
  {"openclaw":{"emoji":"🍌","homepage":"https://docs.kie.ai/cn/market/image-models/google/nano-banana-2.md","os":["darwin","linux","win32"],"requires":{"bins":["python3"],"env":["KIE_API_KEY"]},"primaryEnv":"KIE_API_KEY"}}
---

# Kie Nano Banana 2

Use this skill to run the full Kie nano-banana-2 workflow: upload reference images, create a generation task, poll every 5 seconds for up to 5 minutes, and deliver or reuse the final result according to the task context.

## Quick workflow

1. Confirm `KIE_API_KEY` is available in the environment.
2. Decide whether the user request is:
   - text-to-image: prompt only
   - image-to-image: one reference image
   - multi-reference generation: multiple reference images
3. For local reference files, upload them to Kie first with `scripts/kie_nano_banana.py upload` or use `run` and let the script upload automatically.
4. Create the task with model `nano-banana-2`.
5. Poll task status every 5 seconds, up to 5 minutes.
6. Decide how to use the generated image based on the user’s goal and current task context.
7. If the user directly asked for an image to view, receive, compare, approve, or save, send the generated image itself to the user as media.
8. If the generated image is primarily an intermediate asset for a larger workflow, keep using it in that workflow and only send it to the user when doing so is helpful or explicitly requested.
9. If direct media delivery is unavailable or fails, fall back to using or sharing the first result URL.
10. Keep the full URL array available in case the API evolves.

## Operational rules

- Read `references/kie-api.md` if you need the raw request and response fields.
- Use environment variable `KIE_API_KEY`. Do not hardcode secrets into the skill.
- Use local-file stream upload for local images by default.
- Use URL upload when the reference image is already publicly reachable.
- Support up to 14 reference images because the API accepts at most 14 URLs.
- Expect generated result URLs to be temporary. If the user needs persistence, tell them to download or store the image elsewhere promptly.
- Decide whether to send the generated image to the user based on task intent, not by a rigid always-send rule.
- Prefer direct image delivery when the image is itself the requested output.
- Do not interrupt a larger multi-step workflow just to send an intermediate image unless the user asked for it or it would clearly help with confirmation or review.
- If the channel cannot send remote media directly, or media delivery fails, fall back to sending the image URL in the reply when the user needs the result.
- Uploaded reference files also expire after 3 days.
- If polling reaches the 5-minute limit, report timeout clearly and include the task ID so the task can be checked later.

## Preferred commands

Run from the skill directory or reference the script by absolute path.

### End-to-end generation

```bash
python3 scripts/kie_nano_banana.py run \
  --prompt "一只穿宇航服的香蕉站在月球上，电影光效，高细节" \
  --reference ./ref1.png \
  --reference https://example.com/ref2.jpg \
  --aspect-ratio 1:1 \
  --resolution 2K \
  --output-format jpg
```

This command:
- uploads each local or remote reference image to Kie
- creates the nano-banana-2 task
- polls until success/failure/timeout
- prints JSON including `taskId`, `firstResultUrl`, `resultUrls`, and `uploadedReferenceUrls`
- if used from an OpenClaw conversation, the agent should decide whether to send the final image or keep it as an intermediate asset based on the task context
- if the user needs the result delivered and media delivery is unavailable, the agent should fall back to replying with the final image URL

### Upload only

```bash
python3 scripts/kie_nano_banana.py upload ./reference.png --mode stream
```

### Create only

```bash
python3 scripts/kie_nano_banana.py create \
  --prompt "未来感香蕉飞船，霓虹夜景" \
  --image-url https://kieai.redpandaai.co/files/images/ref-1.png \
  --aspect-ratio 16:9 \
  --resolution 2K
```

### Poll only

```bash
python3 scripts/kie_nano_banana.py poll task_nano-banana-2_1765178625768
```

## Parameter guidance

- `--prompt`: required. Keep it explicit about subject, style, camera, lighting, and composition.
- `--reference`: repeat for each local path or public URL reference image.
- `--aspect-ratio`: default `auto`.
- `--resolution`: `1K`, `2K`, or `4K`.
- `--output-format`: `jpg` or `png`.
- `--interval`: default 5 seconds.
- `--timeout-seconds`: default 300 seconds.

## Error handling

- If upload fails, stop and show the API error instead of continuing with partial inputs.
- If task creation fails, report the HTTP/code/message payload.
- If task state becomes `fail`, surface `failCode` and `failMsg`.
- If `resultJson` cannot be parsed, report that the task succeeded but the result payload was malformed.
- If sending the generated image as media fails in a context where the user should receive it, retry once with the direct image URL in the chat reply.

## Resources

### scripts/
- `kie_nano_banana.py`: unified CLI for upload, create, poll, and end-to-end run.

### references/
- `kie-api.md`: concise field reference for Kie upload, task creation, and task polling endpoints.
