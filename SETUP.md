# Profile progress setup

Upload the files and directories from this package to the root of `Suryao07/Suryao07` (default branch). Keep your existing `banner.png` and `edited.jpg`. Replace your README with the single included `README.md`; do not upload both previous README variants.

- `README.md`: existing terminal-themed profile with a date-labelled TryHackMe progress card.
- `.github/workflows/profile-stats.yml`: daily GitHub stats, language card and contribution snake.
- `.github/workflows/tryhackme-progress.yml`: one daily ordinary request for public TryHackMe stats (09:13 IST); does not bypass any protections.
- `scripts/update_tryhackme.py`: standard-library generator for the progress card.
- `profile/tryhackme.svg`: initial card; only the last reported Top 3% is populated.

In GitHub Actions, run **Update profile statistics** and **Refresh TryHackMe progress** once. The repository must allow the workflow's `contents: write` permission. No personal access token, TryHackMe password, or session cookies are required. The workflows run independently; GitHub cards may update even if TryHackMe refuses its request.

The public TryHackMe endpoint is observed, not a guaranteed supported integration. It may return a challenge, 403 or 429, change its schema, or omit metrics. If the request is denied, no numbers are overwritten and the job reports a failure. If denial persists, disable the TryHackMe workflow rather than repeatedly attempting blocked access. Use the live profile link or the manual snapshot option instead. GitHub image caching can delay the displayed result. Streak is not shown because a reliably available public streak field was not established.

## Manual fallback (optional)

In a local checkout of your profile repository, create a temporary JSON file containing only public numbers you have personally verified on your own profile. The accepted keys are `topPercentage`, `rank`, `totalPoints`, `completedRoomsNumber`, `badgesNumber`, and `level`. Omit fields you don't know. For example, a snapshot with just the last reported percentile would contain `{"topPercentage": 3}` (update this to the actual current value). Then run:

```sh
python scripts/update_tryhackme.py --manual-json my-public-stats.json
git add profile/tryhackme.svg
git commit -m "Update TryHackMe progress snapshot"
git push
```

Do not add private account data or the input JSON file to the repo. The generated card is dated and marked as a manual snapshot. The profile link remains available for live verification.

The GitHub card workflow uses third-party actions; review their code and permissions before enabling. Scheduled workflows can be disabled by GitHub after extended inactivity. The full workflow has not been run in your account.
