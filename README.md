# kie-nano-banana-2-skill

OpenClaw skill for Kie's `nano-banana-2` image model.

This skill supports:

- text-to-image
- image-to-image
- multi-reference image generation
- Kie file upload for local reference images
- task creation + polling + final result retrieval

It is designed to be reusable across OpenClaw projects with minimal setup.

## What this skill does

The skill teaches an OpenClaw agent how to:

1. upload local images to Kie's file service
2. create a `nano-banana-2` generation task
3. poll task status every 5 seconds for up to 5 minutes
4. use the generated result according to task context
   - send the image to the user when the image is the requested output
   - keep it as an intermediate asset when it is part of a larger workflow
   - fall back to the final image URL when direct media delivery is unavailable

## Requirements

- OpenClaw
- `python3`
- Python package: `requests`
- a Kie API key

## Configuration

Set your Kie API key through OpenClaw skill config or environment variables.

### Recommended: OpenClaw skill config

Because the skill declares `primaryEnv: KIE_API_KEY`, you can configure it like this in `openclaw.json`:

```js
{
  skills: {
    entries: {
      "kie-nano-banana-2": {
        enabled: true,
        apiKey: "YOUR_KIE_API_KEY"
      }
    }
  }
}
```

### Alternative: environment variable

```bash
export KIE_API_KEY="YOUR_KIE_API_KEY"
```

## Install

### Option 1: copy the skill folder

Place this folder in one of OpenClaw's skill locations:

- shared: `~/.openclaw/skills/kie-nano-banana-2`
- workspace: `<workspace>/skills/kie-nano-banana-2`

### Option 2: package and distribute as `.skill`

Package it with the OpenClaw skill packager if needed.

## Files

```text
SKILL.md
references/kie-api.md
scripts/kie_nano_banana.py
```

## Command examples

### End-to-end generation

```bash
python3 scripts/kie_nano_banana.py run \
  --prompt "A cute futuristic lobster mascot, flat illustration, clean blue background" \
  --aspect-ratio 1:1 \
  --resolution 1K \
  --output-format jpg
```

### Image-to-image

```bash
python3 scripts/kie_nano_banana.py run \
  --prompt "Keep the lobster design, change only the background to pure blue" \
  --reference ./lobster.jpg
```

### Upload only

```bash
python3 scripts/kie_nano_banana.py upload ./reference.png --mode stream
```

### Create only

```bash
python3 scripts/kie_nano_banana.py create \
  --prompt "Minimal flat lobster avatar" \
  --aspect-ratio 1:1 \
  --resolution 1K
```

### Poll only

```bash
python3 scripts/kie_nano_banana.py poll <task_id>
```

## Behavior notes

- Poll interval: 5 seconds
- Max polling time: 5 minutes
- Supports up to 14 reference images
- Uploaded reference files are temporary
- Result URLs may expire quickly

## Limitations

- This skill currently depends on Python `requests`.
- Direct media delivery in chat depends on the target channel and source URL behavior.
- Sandboxed agent runs may need separate env setup for `KIE_API_KEY`.

## Security notes

- Do not commit real API keys.
- Configure secrets through OpenClaw config or environment variables.
- Rotate keys immediately if they were ever exposed.

## Upstream docs

- Kie docs: https://docs.kie.ai
- Nano Banana 2 docs: https://docs.kie.ai/cn/market/image-models/google/nano-banana-2.md
- OpenClaw docs: https://docs.openclaw.ai

## License

Add your preferred license in this repository.
