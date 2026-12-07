# X SuperAgent MultiSkills

[![Test all skills](https://github.com/vpicciuolo/X-SuperAgent-MultiSkills/actions/workflows/test.yml/badge.svg)](https://github.com/vpicciuolo/X-SuperAgent-MultiSkills/actions/workflows/test.yml) · [MIT](LICENSE) · Python 3.10+ · 14 Agent Skills

Turn a source into an X post or thread, review the exact wording and target, and measure the result from a CSV export. The writing guides work in an Agent Skills client. The local tools run with Python’s standard library and require no X credentials.

**You control publishing.** This edition stores drafts, approvals and receipts locally. It cannot sign in, read a live feed or post to X. Your chosen AI client may process text remotely.

[Download v1.0.0 ZIP](https://github.com/vpicciuolo/X-SuperAgent-MultiSkills/releases/download/v1.0.0/X-SuperAgent-MultiSkills-1.0.0.zip) · [Setup and removal](docs/QUICKSTART.md) · [Examples](docs/PROMPT_COOKBOOK.md) · [Privacy](SECURITY.md)

## First public release · 7 December 2026

[Version 1.0.0](https://github.com/vpicciuolo/X-SuperAgent-MultiSkills/releases/tag/v1.0.0) brings together **14 skills** for researching, writing and reviewing posts, threads, replies and quotes. The local queue saves the version you approve, flags duplicate drafts and records the outcome you enter. The CSV report distinguishes missing values from zero.

For LinkedIn, use the companion [LinkedIn SuperAgent MultiSkills](https://github.com/vpicciuolo/Linkedin-SuperAgent-MultiSkills). Both projects use the same [MIT license](LICENSE).

<details>
<summary>Verify the ZIP before unpacking</summary>

Save the [ZIP](https://github.com/vpicciuolo/X-SuperAgent-MultiSkills/releases/download/v1.0.0/X-SuperAgent-MultiSkills-1.0.0.zip) and its [SHA-256 checksum](https://github.com/vpicciuolo/X-SuperAgent-MultiSkills/releases/download/v1.0.0/X-SuperAgent-MultiSkills-1.0.0.sha256) in the same directory. On Linux, run

```sh
sha256sum -c X-SuperAgent-MultiSkills-1.0.0.sha256
```

On macOS, use `shasum -a 256 -c X-SuperAgent-MultiSkills-1.0.0.sha256`. In PowerShell, run `Get-FileHash .\X-SuperAgent-MultiSkills-1.0.0.zip -Algorithm SHA256` and compare the hash with the checksum file.

</details>

## Try it in two minutes

Clone the project or unpack a release. From the project root, run

```sh
python plugins/x-superagent-multiskills/scripts/oyyo_x_worker.py init
python plugins/x-superagent-multiskills/scripts/oyyo_x_worker.py doctor
python plugins/x-superagent-multiskills/scripts/oyyo_x.py lint --text "We moved the search index onto the device. Here is how we tested it offline."
python plugins/x-superagent-multiskills/scripts/oyyo_x.py analytics examples/content-log.csv
```

Use `python3` if that is the Python 3 command on your system. The sample has 1,500 impressions and 15 replies. Its reply rate is 1%. One row has no follow count, so only the other row contributes to the follow rate.

## Use the skills

Open [the plugin folder](plugins/x-superagent-multiskills) in a compatible client or load its skill directories as described in the [setup guide](docs/QUICKSTART.md). For a first session, try this prompt.

> Use $oyyo-x. Turn my release notes into one short post and a three-part thread. Flag any claim that needs a source, show me both drafts and stop for review.

| Skill | Use it for |
| --- | --- |
| [`oyyo-x`](plugins/x-superagent-multiskills/skills/oyyo-x/SKILL.md) | X SuperAgent |
| [`oyyo-x-setup`](plugins/x-superagent-multiskills/skills/oyyo-x-setup/SKILL.md) | Workspace setup |
| [`x-strategy`](plugins/x-superagent-multiskills/skills/x-strategy/SKILL.md) | X strategy |
| [`x-profile`](plugins/x-superagent-multiskills/skills/x-profile/SKILL.md) | Profile review |
| [`x-voice-lab`](plugins/x-superagent-multiskills/skills/x-voice-lab/SKILL.md) | Writing voice |
| [`x-research`](plugins/x-superagent-multiskills/skills/x-research/SKILL.md) | Evidence review |
| [`x-post-writer`](plugins/x-superagent-multiskills/skills/x-post-writer/SKILL.md) | Post writer |
| [`x-thread-writer`](plugins/x-superagent-multiskills/skills/x-thread-writer/SKILL.md) | Thread writer |
| [`x-reply`](plugins/x-superagent-multiskills/skills/x-reply/SKILL.md) | Reply writer |
| [`x-quote-post`](plugins/x-superagent-multiskills/skills/x-quote-post/SKILL.md) | Quote post |
| [`x-community-map`](plugins/x-superagent-multiskills/skills/x-community-map/SKILL.md) | Community map |
| [`x-live-audit`](plugins/x-superagent-multiskills/skills/x-live-audit/SKILL.md) | Account audit |
| [`x-analytics`](plugins/x-superagent-multiskills/skills/x-analytics/SKILL.md) | X analytics |
| [`x-worker`](plugins/x-superagent-multiskills/skills/x-worker/SKILL.md) | Approval queue |

## How approvals work

1. Start in manual mode with read scope. Drafting and linting need no account connection.
2. To queue a post, select a local scope that permits publishing work. Review the stored text, destination and account with `action show`.
3. Approve only that version. Changes to the approved text or target invalidate completion. Each file attachment supplied as a text payload is copied into the local draft.
4. Publish manually if you choose. Record the actual outcome and link. The queue cannot verify a live post.

Browser-assisted and official-API settings only record your intended workflow. They do not install a browser bot or API adapter. Check [X’s automation rules](https://help.x.com/en/rules-and-policies/x-automation) before connecting other software. Results depend on the account, audience and context. No growth, distribution, compliance or account safety is guaranteed.

## Development

The [7 December test run](https://github.com/vpicciuolo/X-SuperAgent-MultiSkills/actions/runs/47847582172) passed all 15 tests on Python 3.10 and 3.13 across Linux, Windows and Intel macOS. To validate your copy, run

```sh
python plugins/x-superagent-multiskills/scripts/validate_pack.py
python -m unittest discover -s plugins/x-superagent-multiskills/tests -v
```

[Architecture](docs/ARCHITECTURE.md) · [Research notes](docs/ALGORITHM_RESEARCH.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

Part of [OYYO ONE AI](https://oyyo.one) · [Vincenzo Picciuolo](https://github.com/vpicciuolo) · [HRN Innovation Technologies Ltd](https://hrn.ae)

VINCENZO PICCIUOLO (C) 2026 HRN INNOVATION TECHNOLOGIES LTD

Free and open source under the [MIT License](LICENSE).
