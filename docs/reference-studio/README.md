# Reference Studio (Foundation)

Reference Studio is a pre-production layer for turning one or more user-provided video references into an original production plan for YouTube Autopilot.

## Product goal

A reference is evidence, not a script to copy. The system should learn production characteristics and create a new, original video plan:

- Character profiles: visible appearance, silhouette, clothing, proportions, recurring props, expressions, and continuity notes.
- Visual style: medium, palette, lighting, composition, backgrounds, camera framing/movement, and animation language.
- Editing: shot duration, pacing, transitions, hooks, and scene rhythm.
- Audio direction: voice delivery characteristics, music mood/energy/tempo, ambience, and sound-effect placement.
- Story structure: hook, setup, escalation, emotional beats, payoff, and ending — without copying dialogue or the source script.

Use only characters, voices, music, footage, and other protected elements the user owns, has licensed, or is otherwise authorized to use. Otherwise create original alternatives based on high-level characteristics.

## Workflow

1. **Collect references** — start with one video; allow a project to hold up to 10 reference URLs in the first release.
2. **Extract evidence** — obtain legally accessible video frames, timestamps, transcript, and audio features. Do not assume a URL alone gives the model the ability to watch a video.
3. **Analyze** — Claude Free or ChatGPT can analyze the evidence pack supplied by the user. Both use the same prompt and JSON contract.
4. **Import Blueprint** — user pastes/imports the JSON into Autopilot. Free chat plans do not provide a dependable custom direct-send action to this private app; the first version uses copy/paste or a downloaded JSON file.
5. **Review and edit** — show characters, style, script direction, voice/music direction, and scene plan.
6. **Approve** — approval is bound to the exact Blueprint revision/hash. Any edit invalidates approval.
7. **Generate** — only after explicit approval may the existing generation pipeline be called.
8. **Quality check and upload** — run configured checks; upload only when the user has separately enabled and configured the publishing destination and credentials.

## Required approval invariants

- Imported Blueprints begin in `draft`.
- Validated Blueprints can move to `review`.
- Only the authenticated owner can approve.
- Approval stores the approved content hash and timestamp.
- Any content change changes the hash and returns the Blueprint to `draft` or `review`.
- The generation endpoint must independently verify approval and hash; hiding/disabling a UI button is not sufficient.
- Repeated requests for the same approved Blueprint must not create duplicate generation jobs.
- Upload/publishing is a separate explicit setting; approval to generate is not automatically consent to publish.

## First release boundaries

- One reference is the primary supported workflow; up to 10 references can be grouped in a project.
- Claude Free / ChatGPT Free handoff is manual JSON copy/import initially.
- The Blueprint is provider-neutral and contains no provider API keys.
- This foundation document does not claim that the UI, extraction workers, approval gate, or publishing integration are implemented yet.

## Implementation notes

The repository is a FastAPI + Streamlit application. Keep the reference-analysis process separate from the existing rendering pipeline. Use the existing task orchestration only after the approved Blueprint has been adapted into the current video request schema.

For large uploads, FastAPI's `UploadFile` is preferable to reading entire files into memory. For long-running extraction/rendering, use the project's durable queue/worker approach rather than relying on in-process background tasks. See the official FastAPI guidance:
- https://fastapi.tiangolo.com/tutorial/request-files/
- https://fastapi.tiangolo.com/tutorial/background-tasks/
