# Security

Do not put API keys or private documents in issues. Report a sensitive vulnerability through GitHub's private
vulnerability reporting if it is enabled, or contact the repository owner privately.

The code needs no credentials. The build reads only EcoLogits' installed data and the files in this repository.
The source checker (`uv run check-links`) fetches public web pages over https and refuses any other kind of
address. Nothing is sent to those pages beyond the request itself.

The built page is one file. It loads no script, font or style from anywhere else, and it sends nothing anywhere:
the reader's country is read from the time zone their device is set to, inside their browser.

CI scans the locked Python dependencies with pip-audit, the code with Bandit, and the code and its history for
secrets with Gitleaks and detect-secrets. Any finding fails the build. CI also keeps a bill of materials (SBOM) of
the locked dependencies with each run.
