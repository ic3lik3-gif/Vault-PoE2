# Vault for Path of Exile 2

A Windows stash tracker that reads visible stack counts from the game window and estimates their value in Divine and Exalted Orbs. Vault runs locally and uses exchange prices from [poe.ninja](https://poe.ninja/poe2/economy).

## [Download the Windows installer](https://github.com/ic3lik3-gif/Vault-PoE2/releases/latest/download/Vault-Setup-1.4.0-x64.exe)

1. Close any running copy of Vault. Run **Vault-Setup-1.4.0-x64.exe** and click **Install**. The installer is unsigned and includes Python and the required libraries.
2. Launch **Vault for PoE 2** from the desktop or Start menu. Check the league, enter its exact trade league name if needed and click **Open**. Allow a few minutes for the first price and icon download.
3. Leave Vault running or minimized. In PoE 2, clear the stash search, open a tab and move the cursor outside the grid. Hold the tab open for two seconds.
4. Visit each page separately. Vault remembers Rune, Fragment and Breach sub-tabs independently. Revisit a page after moving items to refresh its snapshot.

## Updating Vault

Click **Check for updates** beside the version number. For this private repository, sign in with GitHub CLI or Git Credential Manager using an account with repository access. Vault checks the latest stable GitHub release. When you accept an update, Vault verifies the installer size and SHA-256 against the GitHub asset metadata, installs it in place and reopens. If GitHub access fails, the button offers to open the release page in your browser. The installer remains unsigned.

Use **Search** to filter the selected tab, and click a column heading to change the sort order.

## Inventory and loot per hour

Open your inventory and move the cursor outside the bag for two seconds. The first stable scan sets a baseline. Click **Inventory** for the most recently seen stacks and session gains. Click **Finish session** to save the run. Click **Start session** and open the inventory again when ready. **Pause** suspends capture and the timer. Closing Vault or switching leagues saves the session and starts a fresh one on the next inventory scan.

The movable overlay shows the current session’s estimated gross loot in Divine Orbs, the hourly rate, and elapsed time. Drag to move it, right-click to hide it, or use **Show overlay**. Amounts use German formatting, for example 1.234,56. Rates fluctuate most in the first few minutes.

Only recognized stacks with visible quantities in the 12 × 5 bag count. Open the bag before depositing and let it update after depositing. Gains use prices at observation time. Stash totals stay separate. Vault ignores increases during an already observed stash interaction and keeps the highest observed bag quantities between deposits. It cannot reliably distinguish trades, missed transfers, a withdrawal before the first stash scan, or spending from loot. It does not measure net profit, gear, gold or items never shown in the bag. The timer includes time tabbed out. Inventory scans stay in memory.

## Session history

**History** shows runs from the selected league. Each session begins on the first inventory scan. The current run is saved on inventory updates, every 15 seconds while tracking, on pause and when leaving the app or league. An interrupted run stays available at its last successful save. Reopening Vault starts a separate run. Older versions did not record session history.

Select a session to see the loot curve, active duration, quantities and share of value for each item. Hover over the curve to inspect a point. Earnings use prices at observation time. The overall rate divides all recorded loot by total active hours. It includes the current session and excludes pauses.

Rename runs to compare farming strategies. **Export CSV** saves league summaries with German number formatting and semicolon separators. **Delete** removes a selected completed session after confirmation. Stash actions do not delete run history. The SQLite database is stored locally in the data folder as `sessions.sqlite3`. It stores totals, item gains and timestamps, without inventory screenshots.

## Inventory and Changes tabs

**Inventory** shows the last observed contents and value of the bag. Items that contributed to this session’s loot stay in the list with a zero quantity after you deposit them. Search filters this list.

**Changes** compares recognized inventory quantities between stable scans. It shows quantities before and after, additions, removals and net change in Divine Orbs at current prices. The initial scan is a baseline. Scans with unresolved stacks are skipped for these comparisons.

- **Since last removal** starts just after the most recent scan that saw a quantity decrease. Before any removal, it starts at the first scan.
- **Last removal** shows the scan in which items left the bag, including partial stacks. Vault cannot distinguish deposits from spending or trades.
- **Whole session** includes all observed additions and removals, even if they cancel out.
- **Set checkpoint** saves the last complete bag reading as a comparison point without changing the loot counter. Select **Since checkpoint** to revisit it.

Inventory history and checkpoints are kept in memory for the session. Finishing the session, switching leagues or exiting Vault clears the live checkpoints. The loot breakdown remains in History. The overlay reports estimated gross loot separately from net inventory changes.

## Idols and empty scans

The Idols page uses its own poe.ninja icon and price catalog. Vault retries unknown items in saved Idols snapshots after loading prices. This preserves manual corrections. Tabs with no recognized stacks are skipped. A failed or empty scan does not replace a previous successful snapshot. If you have emptied a previously tracked tab, use **Forget** to remove its old value.

## Reviewing the numbers

- **View scan** shows the last scan. Green boxes indicate priced stacks and orange boxes indicate unpriced stacks. Check for items without boxes as well.
- Double-click a row to correct a name or count until the next scan. Icon similarity does not measure quantity accuracy.
- **Forget all** removes the selected league’s local snapshots and pauses capture. Click **Resume** to start again.
- Prices refresh every 30 minutes while capture is enabled. The total reflects recognized stacks in saved snapshots, including tabs you have not revisited recently.

## Compatibility and limitations

Designed for Windows x64, the English PC interface and 2560 × 1440 borderless mode. Currency and Essence tabs have the most testing. Other resolutions, UI scales, other multi-page tabs, quad tabs, abbreviated counts and overlays can cause missed or incorrect results. Gear and items without visible numeric stacks are excluded. Keep tab labels and colors distinct to avoid merging snapshots.

Vault reads the game window directly, including when another window is in front. Keep PoE 2 running in borderless mode without minimizing it. On systems where background capture is unavailable, the foreground desktop fallback requires a clear view of the game. It cannot see unopened tabs. It sends no game input and requires no account credentials.

## Local data

Vault saves the latest cropped grid and tab label, item counts, settings, prices and icons under `%LOCALAPPDATA%\VaultPoE2\data`. Requests to poe.ninja include the selected league, exchange categories and icon URLs. Vault does not upload stash captures or holdings. Uninstall through Windows Settings. Local data stays on disk until removed. Earlier portable builds use a separate data folder.

## Building on Windows

Use 64-bit Python 3.12 with Tk, PowerShell and Inno Setup 6.7.3. From the repository directory, run the following in a virtual environment.

```powershell
python -m pip install -r requirements.txt pyinstaller==6.22.3
.\build.ps1 -Compiler "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
```

The build runs a packaged self-test before writing the installer to `artifacts`. For development, run `python Vault.pyw`.

## Credits

Dedicated slot coordinates are adapted from [PoE Wealth v1.3.10](https://github.com/dwea0935/PoE-Wealth/tree/v1.3.10/crates/poe-backend/src/poe2_screenshot) by Dwea under the [MIT license](PoE-Wealth-LICENSE.txt). Recognition templates are small grayscale UI samples and digit masks. Path of Exile 2 and its artwork belong to Grinding Gear Games. This independent project is unaffiliated with Grinding Gear Games or poe.ninja.
