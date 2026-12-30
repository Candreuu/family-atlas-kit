# Privacy

**The kit sends nothing.** It has no account, no telemetry and no server. The MCP server talks to your agent over standard input and output. One command uses the network: `companions ID` fetches a public project from GitHub.

**Your agent does send things.** What an agent reads goes to the company that runs its model. If you open your family folder with it, that includes living relatives. Check the terms and training setting of your account. For papers that must not leave the house, use the command line without an agent, or a model that runs on your own computer.

**Your family stays outside the kit.** `init` refuses a folder inside this repository. The new folder has a `.gitignore` that leaves out originals, media, logs and reports. `family.json` and `records/` are not left out, so keep any repository you make of it private.

**Living people**

- Anyone with no death or burial on file counts as living, unless they would be over 110.
- `share make` replaces them with "Living relative", and leaves only the links between people.
- For a death in the last ten years, only the years are shared. Add `"protect": true` to a person for the same treatment at any date.
- `share check` searches text for living people's names, protected dates, email addresses, phone numbers, keys and home folder paths. It cannot read pictures, audio, PDF or nicknames, and it lists what it did not read.
- `media reel` leaves out location, device and dates from JPEG and PNG copies. Films, sound and WebP need `ffmpeg` or `exiftool`, and are left out if those are missing. GIF files are copied as they are. Words written *in* a picture stay.

These are aids, not a guarantee. Look at a copy yourself before you send it.

**Reporting a problem.** Open an issue without family data in it. Use the invented Marlow family to show the fault.
