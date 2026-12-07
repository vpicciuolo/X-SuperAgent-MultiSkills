# Install, try and remove

Download a [release](https://github.com/vpicciuolo/X-SuperAgent-MultiSkills/releases) or use Git.

```sh
git clone https://github.com/vpicciuolo/X-SuperAgent-MultiSkills.git
cd X-SuperAgent-MultiSkills
python plugins/x-superagent-multiskills/scripts/validate_pack.py
```

The command-line tools need Python 3.10 or later. Keep the plugin directory intact, including its hidden manifests, scripts, templates and references. For a client that supports local plugin folders, select `plugins/x-superagent-multiskills`. In a file-aware chat you can point directly to `plugins/x-superagent-multiskills/skills/oyyo-x/SKILL.md`. For a skills-only client, preserve the layout so relative references still resolve.

## Review a draft locally

Run these commands from the checkout. Use a disposable example account label. The publish scope permits local queue entries. It grants no access to X.

```sh
python plugins/x-superagent-multiskills/scripts/oyyo_x_worker.py init
python plugins/x-superagent-multiskills/scripts/oyyo_x_worker.py mode set manual --scope publish --account-label example
python plugins/x-superagent-multiskills/scripts/oyyo_x_worker.py action add publish_post "Offline demo" --content "Our offline search demo now runs with Wi-Fi disabled."
python plugins/x-superagent-multiskills/scripts/oyyo_x_worker.py action list
```

Replace `ACTION_ID` with the ID returned by the queue.

```sh
python plugins/x-superagent-multiskills/scripts/oyyo_x_worker.py action show ACTION_ID
```

Review the full text. To discard this example, run `action cancel ACTION_ID` with the same worker. For a real draft, use `action approve ACTION_ID` only after explicit review. When you have actually published it, use `action finish ACTION_ID succeeded --receipt-url URL`. For a confirmed failure use `action finish ACTION_ID failed --message "reason"`. An uncertain outcome should remain unresolved until checked.

## Workspace and removal

By default, state is in `.oyyo-x/` under the current working directory. To use another folder, put `--workspace PATH` before the subcommand, or set `OYYO_X_HOME`. Use one folder per account and run only one worker at a time. State is plain text. The default time offset is UTC. Local caps count queued items on the day they enter the queue.

To uninstall, remove the plugin from your client and remove the checkout. First copy any workspace you want to retain elsewhere. Removing a checkout also removes state inside it. Delete an external workspace separately only when you intend to discard its records.
