#!/usr/bin/env python3
"""
Backup Checker Script
Checks if a git repository has uncommitted changes, unpushed commits, or untracked files.
"""

import subprocess
import sys
import os

def run_git_command(cmd, cwd=None):
    """Run a git command and return its output, or None on error."""
    try:
        result = subprocess.run(
            ['git'] + cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False
        )
        if result.returncode != 0:
            # For some commands, non-zero exit might be expected (e.g., no unpushed commits)
            # We'll return the output anyway and let the caller decide.
            return result.stdout.strip()
        return result.stdout.strip()
    except Exception as e:
        return None

def check_git_repo(path):
    """Check if the given path is a git repository."""
    # Check for .git directory
    git_dir = os.path.join(path, '.git')
    if os.path.isdir(git_dir):
        return True
    # Also check if git rev-parse works
    output = run_git_command(['rev-parse', '--is-inside-work-tree'], cwd=path)
    return output == 'true'

def main():
    # Get the path from command line argument or use current directory
    if len(sys.argv) > 1:
        repo_path = sys.argv[1]
    else:
        repo_path = os.getcwd()

    # Ensure the path exists
    if not os.path.exists(repo_path):
        print(f"Error: Path '{repo_path}' does not exist.")
        sys.exit(1)

    # Check if it's a git repository
    if not check_git_repo(repo_path):
        print(f"Error: '{repo_path}' is not a git repository.")
        sys.exit(1)

    # Initialize status flags
    uncommitted = False
    unpushed = False
    untracked = False

    # Check for uncommitted changes (git status --porcelain)
    status_output = run_git_command(['status', '--porcelain'], cwd=repo_path)
    if status_output is not None and status_output != '':
        uncommitted = True

    # Check for untracked files (git ls-files --others --exclude-standard)
    untracked_output = run_git_command(['ls-files', '--others', '--exclude-standard'], cwd=repo_path)
    if untracked_output is not None and untracked_output != '':
        untracked = True

    # Check for unpushed commits (git log origin/main..HEAD --oneline)
    # First, check if there's a remote named 'origin' and a branch 'main'
    # We'll try to run the command and if it fails (e.g., no remote), we'll consider it as not having unpushed.
    unpushed_output = run_git_command(['log', 'origin/main..HEAD', '--oneline'], cwd=repo_path)
    # If the command returns empty, there are no unpushed commits.
    # If it returns non-empty, there are unpushed commits.
    # However, if the command fails (e.g., remote doesn't exist), we'll get None or an error message.
    # We'll treat any non-empty output as unpushed commits, and if the command fails we'll assume no unpushed (or handle error).
    if unpushed_output is not None and unpushed_output != '':
        unpushed = True
    # Note: If the command fails (returns None), we leave unpushed as False.

    # Print color-coded summary
    # Green check for backed up (no uncommitted, no unpushed, no untracked)
    # Yellow warning for uncommitted
    # Red cross for unpushed
    # We'll also note untracked as part of uncommitted? Actually, untracked files are shown in git status --porcelain as '??'
    # So our uncommitted flag already includes untracked? Let's see: git status --porcelain shows untracked as '??'
    # Therefore, we don't need a separate untracked flag for the summary? But the requirement says to check for untracked files.
    # We'll keep the untracked check and maybe include it in the uncommitted warning? Or show separately?
    # The requirement: print color-coded summary (green ✓ backed up, yellow ⚠ uncommitted, red ✗ unpushed)
    # It doesn't mention untracked in the summary. So we'll just note that uncommitted includes changes and untracked.
    # However, we did the untracked check separately. We can either:
    #   - Use the untracked check to set the uncommitted flag (if we didn't already have it from status)
    #   - Or, we can note that the status --porcelain already includes untracked.

    # Let's adjust: we'll run status --porcelain and if there's any output, that means either changes or untracked.
    # So we can remove the separate untracked check and just rely on status --porcelain for uncommitted (which includes untracked).
    # But the requirement says to check for untracked files (git ls-files --others --exclude-standard). So we must do that check.
    # We'll do both and then set uncommitted if either status shows changes or there are untracked files.

    # Actually, let's redo the checks to be clear:

    # We'll do:
    #   uncommitted_changes: from git diff-index --quiet HEAD -- (if fails, then changes)
    #   untracked_files: from git ls-files --others --exclude-standard (if output, then untracked)
    #   unpushed: from git log origin/main..HEAD --oneline (if output, then unpushed)

    # But to keep it simple and match the requirement, we'll do as the requirement says and then:
    #   If there are uncommitted changes OR untracked files -> yellow ⚠
    #   If there are unpushed commits -> red ✗
    #   If none of the above -> green ✓

    # We already have:
    #   uncommitted: from status --porcelain (which includes both changes and untracked)
    #   untracked: from ls-files (which is redundant with status for untracked, but we'll keep it as per requirement)
    #   unpushed: from log

    # However, note that status --porcelain might be empty if there are only untracked files? No, it shows untracked as '??'.
    # So if there are untracked files, status --porcelain will not be empty.

    # Therefore, we can just use the status --porcelain for uncommitted (which includes untracked) and the log for unpushed.
    # But the requirement says to check for untracked files with a specific command, so we'll do that and then set a flag.

    # Let's change: we'll have three flags:
    #   has_uncommitted: from git diff --quiet HEAD (if exit code 1, then changes)
    #   has_untracked: from git ls-files --others --exclude-standard (if output, then untracked)
    #   has_unpushed: from git log origin/main..HEAD --oneline (if output, then unpushed)

    # We'll implement that to be safe.

    # Let's recompute with the three separate checks:

    # Reset flags
    has_uncommitted = False
    has_untracked = False
    has_unpushed = False

    # Check for uncommitted changes (tracked files modified)
    # We can use: git diff-index --quiet HEAD --
    diff_result = subprocess.run(
        ['git', 'diff-index', '--quiet', 'HEAD', '--'],
        cwd=repo_path,
        capture_output=True
    )
    if diff_result.returncode != 0:
        has_uncommitted = True

    # Check for untracked files
    untracked_output = run_git_command(['ls-files', '--others', '--exclude-standard'], cwd=repo_path)
    if untracked_output is not None and untracked_output != '':
        has_untracked = True

    # Check for unpushed commits
    unpushed_output = run_git_command(['log', 'origin/main..HEAD', '--oneline'], cwd=repo_path)
    if unpushed_output is not None and unpushed_output != '':
        has_unpushed = True

    # Now, for the summary:
    #   Backed up (green) if: no uncommitted, no untracked, no unpushed
    #   Uncommitted (yellow) if: uncommitted or untracked (but note: we might want to show yellow for either)
    #   Unpushed (red) if: unpushed (regardless of the others? The requirement says to print a summary with three states? Actually, it says:
    #       Print color-coded summary (green ✓ backed up, yellow ⚠ uncommitted, red ✗ unpushed)
    #   It doesn't say what to do if both uncommitted and unpushed. We'll show both? Or prioritize?
    #   Let's assume we want to show all that apply? But the example only shows one.
    #   We'll do: if there's any unpushed, show red (since unpushed is more critical?).
    #   Otherwise, if there's uncommitted or untracked, show yellow.
    #   Otherwise, show green.

    if has_unpushed:
        print("\033[91m✗ Unpushed commits\033[0m")  # Red
    elif has_uncommitted or has_untracked:
        print("\033[93m⚠ Uncommitted changes or untracked files\033[0m")  # Yellow
    else:
        print("\033[92m✓ Backed up\033[0m")  # Green

    # Additionally, we can print details if needed? The requirement doesn't ask for details, just the summary.
    # But let's output a bit more for clarity? The requirement says "Simple CLI" and "Print color-coded summary".
    # We'll stick to just the summary line.

if __name__ == "__main__":
    main()