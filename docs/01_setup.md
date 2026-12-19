# 01 Setup

Ask your agent to check and install these (it asks before installing anything).

| Tool | Why | Notes |
|---|---|---|
| Blender 5.x | everything 3D | run headless from scripts (`blender -b file.blend -P script.py`) |
| ffmpeg | frames, sheets, cuts, checks | on PATH |
| Claude (Code tab) or Codex CLI + GPT-6.3 Astra | director + builders | builders run from the terminal, never by clicking an app on screen |
| Unreal Engine 5.x + MetaHuman | the hero character | see `03_characters.md` |
| An open-source video-to-motion tool (I used RGB MoCap) | real body + face motion from video | see below |
| Python 3.11+ | small helper scripts | |

## Installing the motion tool (any gated-model tool works the same way)
1. Give the tool's GitHub link to your agent and say "install this".
2. Some models are gated. The agent gives you a Hugging Face link.
3. You open it, sign in or sign up, fill in the form, submit.
4. Wait for the approval email.
5. Tell the agent "they approved". It downloads the models and finishes the setup.

Tips:
- If the installer downloads slowly, ask the agent to pre-fetch the files in parallel; most installers hash-check and skip them.
- Keep tokens in a local file the agent never prints. Read-only tokens are enough.
- Prefer the commercial-use model route if you plan to monetize.

## The builder runner
Make one small script that takes a step number, reads `prompts/NNN-name.prompt.md`, runs the builder, and saves
`logs/NNN.jsonl` + `logs/NNN.final.md`, and can resume the same thread by name. Long builder logs get huge (hundreds of MB):
start a fresh thread per big step.
