# Undo recipes

Check `git status` and `git log --oneline -5` before and after each of these.

| Situation | Command | Notes |
|---|---|---|
| Typo in the last commit message (not pushed) | `git commit --amend` | Pushed already? Only amend on your own branch, then `git push --force-with-lease`. |
| Forgot a file in the last commit (not pushed) | `git add file && git commit --amend --no-edit` | |
| Undo the last commit, keep the changes | `git reset --soft HEAD~1` | Changes stay staged. |
| Unstage a file | `git restore --staged file` | |
| Discard local changes to a file | `git restore file` | Irreversible for uncommitted edits. |
| Get one file back from main | `git restore --source origin/main file` | |
| Undo a commit that is already on main | `git revert <sha>` then push | Never rewrite main's history. |
| Undo a merged PR | `git revert -m 1 <merge-sha>` (or GitHub's Revert button) | |
| Committed to main instead of a branch (not pushed) | `git switch -c feat/x` then `git switch main && git reset --hard origin/main` | The commits move to the new branch. |
| Lost commits after a reset or bad rebase | `git reflog`, find the sha, `git switch -c rescue <sha>` | Reflog keeps about 90 days of local history. |
| Abort a rebase or merge in progress | `git rebase --abort` / `git merge --abort` | |
| Save work to switch branches | `git stash push -m "wip upload"`, later `git stash pop` | `git stash list` to see them. |
| Remove a file from Git but keep it locally | `git rm --cached file` and add it to `.gitignore` | |
| Pulled and got a messy merge | `git reset --hard ORIG_HEAD` (if nothing else changed) | Use `git pull --rebase` by default: `git config pull.rebase true`. |

## A secret was committed

1. **Rotate the secret immediately** (new key in the provider's dashboard, update the host's env vars). Treat it as leaked even if the repo is private or the commit was removed.
2. Remove it from the code, read it from an env var, add the file to `.gitignore`, commit.
3. If the repository is public or shared widely, purge history with `git filter-repo --path .env --invert-paths` (or BFG), force-push, and ask everyone to re-clone. GitHub may still cache the old commit; rotation is what actually protects you.
4. Turn on GitHub secret scanning and push protection.
