# Vault for Path of Exile 2

A Windows stash tracker that reads visible stack counts from the game window and estimates their value in Divine and Exalted Orbs. Vault runs locally and uses exchange prices from [poe.ninja](https://poe.ninja/poe2/economy).

## [Download the Windows installer](https://github.com/ic3lik3-gif/Vault-PoE2/releases/latest/download/Vault-Setup-1.7.4-x64.exe)

1. Close any running copy of Vault. Run **Vault-Setup-1.7.4-x64.exe** and click **Install**. The installer is unsigned and includes Python and the required libraries.
2. Launch **Vault for PoE 2** from the desktop or Start menu. Check the league, enter its exact trade league name if needed and click **Open**. Allow a few minutes for the first price and icon download.
3. Leave Vault running or minimized. In PoE 2, clear the stash search, open a tab and move the cursor outside the grid. Hold the tab open for two seconds.
4. Visit each page separately. Vault remembers Rune, Fragment and Breach sub-tabs independently. Revisit a page after moving items to refresh its snapshot.

## Updating Vault

Click **Check for updates** beside the version number. No GitHub sign-in is required. Vault checks the latest stable GitHub release. Checking never restarts Vault. When an update is available, click **Install … & restart** when you are ready to end the current session. Vault shows progress inline, verifies the installer size and SHA-256 against GitHub metadata, saves the session, installs quietly and reopens. Errors checking or downloading appear in the footer. Installation logs are stored beside the downloaded installer under the local VaultPoE2 updates folder. The installer remains unsigned.

Use **Exalted** or **Chaos** next to the converted total to choose the secondary stash currency. Vault remembers your choice. The primary total stays in Divine Orbs. The session strip charts cumulative earnings when there is room.

Choose **All tabs** above the stash list to combine item quantities and values across all saved tabs and sub-tabs for the current league. Search shows a filtered subtotal. Double-click an item for its locations, then double-click a location to open that tab. Unknown stacks stay in their individual snapshots.

### Scan review

Click **Review scans** below the stash table to see warnings across all saved tabs. **Show stack** selects the source row. Double-click it to correct the name or quantity. **Mark reviewed** clears a warning without changing totals. Unknown stacks stay unpriced until corrected or recognized. The Inventory view also highlights weak matches.

Icon similarity below 87% triggers a warning. This score measures image similarity, not the probability of a correct match. Vault compares totals for the same item on the same tab, so splitting or moving stacks within it is fine. It flags fourfold changes with a larger count of at least 10, twofold changes of at least 100 units, and disappearances of 10 or more units or any Divine Orbs. Only usable scans are compared. Legitimate transfers can trigger these checks. Review warnings do not reverse transfers or adjust session earnings.


Use **Search** to filter the selected tab, and click a column heading to change the sort order.

## Inventory and loot per hour

Open your inventory and move the cursor outside the bag for two seconds. The first stable scan sets a baseline. Click **Inventory** for the most recently seen stacks and session gains. **Stop session** saves the current run and stops inventory earnings and map tracking, even after restarting Vault or switching leagues. Stash snapshots still update while capture is enabled. **Start session** starts a fresh timer and resumes capture. **New session** saves the current run and starts another in one step. Open the inventory to set the new baseline. **Pause** suspends capture and the timer. While tracking, closing Vault or switching leagues saves the session and starts a fresh one on the next inventory scan or detected map entry.

The movable overlay shows the current session’s estimated gross loot in Divine Orbs, the hourly rate, and elapsed time. Drag to move it, right-click to hide it, or use **Show overlay**. Amounts use German formatting, for example 1.234,56. Rates fluctuate most in the first few minutes.

Only recognized stacks with visible quantities in the 12 × 5 bag count. Open the bag before depositing and let it update after depositing. Gains use prices at observation time. Stash totals stay separate. Vault ignores increases during an already observed stash interaction and keeps the highest observed bag quantities between deposits. It cannot reliably distinguish trades, missed transfers, a withdrawal before the first stash scan, or spending from loot. It does not measure net profit, gear, gold or items never shown in the bag. The timer includes time tabbed out. Inventory scans stay in memory.

## Maps and settings

Inventory and earnings include supported exchange stacks by default. Gear stays excluded. **Settings → Tracking → Limit inventory to basic currency and omens** keeps omens even though the price feed groups them under Ritual. Switching the filter sets a fresh bag baseline and clears change checkpoints. Already recorded gains stay in the session. Stash snapshots keep all supported categories.

**Maps** reads area transitions locally from the game’s Client.txt. Use **Browse** if Vault cannot locate it. Open your bag before the first map and again before depositing. Map time begins when Vault detects entry, excludes hideout breaks and groups re-entry to the same instance within a session. The first complete scan within 90 seconds after returning can still add loot to that map. Select a row for its top pickups. Only visible quantity changes can be attributed. A missed scan, unsupported zone or late pickup can affect the estimate. Session history includes map runs and deleting a session removes its map rows.

Vault compares a visible stash page with its previous snapshot to exclude matching withdrawals on the first scan. Later bag increases while stashing are excluded. **Exclude all gains while the stash is open** also excludes the first scan. The deposit and withdrawal counters estimate quantities moved, not the number of clicks.

Use **Settings → Display** for table density, compact layout, overlay size, opacity, position and click-through. Disable click-through here to drag again. **Hotkeys** are global while Vault is running. All five actions start unassigned. Clear a field and save to remove a binding. Automatic UI scale detection uses the stash and inventory titles. Check the detected size on Maps.

When Vault starts mid-map without a prior bag reading, it can estimate the first batch from observed deposits during that instance or within 90 seconds of leaving. The Inventory footer flags this estimate. It can include supplies already in your bag, so open your bag before mapping for accurate results. Disable this fallback in Settings → Tracking or enable strict mode. The overlay prompts you to open the bag until a baseline is available. If Vault never sees an item, it cannot recover it from an unseen stash tab.

Local diagnostic files `scans.log` and `scans.previous.log` in the data folder record timestamps, panel visibility and counts for troubleshooting. They rotate at 128 KiB and contain no screenshots or item names.

## Net worth history

Open **Charts → Net worth** or click **View history** in the stash banner. The chart tracks the total of all priced stash stacks. Inventory is excluded to avoid counting transfers twice. Net worth changes reflect price moves, added or forgotten tabs and changes in quantities. A missing price is excluded and counted under Unpriced.

Vault saves local snapshots per league when values or coverage change and roughly hourly while open. History starts with the first snapshot on this version. Select 24 hours, 7 days, 30 days or all time. Click the chart or table to inspect a point. Clearing session history leaves these stash records intact.

The sortable **Δ** column shows each item’s unit price change in div relative to the available price sample closest to 24 hours earlier. The heading shows the approximate comparison interval. Open Charts → Net worth to see the reference timestamp. A dash means no comparable price. Saved tabs older than 24 hours show an orange warning until rescanned. Their last observed quantities remain included.

## Earnings chart

Open **Charts → Earnings** and select a session. The live div/h readout and saved graphs in **History** link directly to the same page. The embedded chart follows recorded loot on the active session clock. Drag across the chart to measure any interval, click to pin the value at a point, or select a table row to highlight its range. Right-click or choose **Reset selection** to clear it.

Use **Hourly**, **30 minutes**, **15 minutes**, **5 minutes**, or **Every change**. The last incomplete interval uses its actual duration. Each row gives the start balance, loot gained, total at the end and hourly pace. Every change shows individual observations and the average pace since the session began. Values use stored scan prices. Time reflects when Vault recorded the gain and excludes pauses. Manual corrections have approximate timing.

## Session history

**History** shows runs from the selected league. Each session begins on the first inventory scan. The current run is saved on inventory updates, every 15 seconds while tracking, on pause and when leaving the app or league. An interrupted run stays available at its last successful save. Reopening Vault starts a separate run. Older versions did not record session history.

Select a session to see the loot curve, active duration, quantities and share of value for each item. Hover over the curve to inspect a point. Earnings use prices at observation time. The overall rate divides all recorded loot by total active hours. It includes the current session and excludes pauses.

Rename runs to compare farming strategies. **Export CSV** saves league summaries with German number formatting and semicolon separators. **Delete** removes a selected completed session after confirmation. **Clear all history** requires confirmation and permanently removes sessions and map runs across all leagues. It stops the current session and leaves stash snapshots, preferences and exported files intact. Stash actions do not delete run history. The SQLite database is stored locally in the data folder as `sessions.sqlite3`. It stores totals, item gains and timestamps, without inventory screenshots.

## Deposit receipts and strategy comparisons

The overlay reports when Vault needs a bag scan, when a scan is ready or partial, and when moving the cursor may help. **Inventory → Last deposit** shows the last observed batch. **History → Last deposit** opens the saved receipt for the selected session. Deposits during one stash visit are grouped until a 30-second gap. Values use prices at observation time. Previously counted gains, first-map estimates and likely redeposited withdrawals are shown separately. Other quantities include starting items and unmatched transfers. If a stack becomes readable in a previously obscured or unresolved slot within three seconds of opening the stash, Vault can estimate it on deposit. Matching stash decreases, previously empty slots and strict mode prevent this fallback. Mixed stacks can be ambiguous. A receipt can only show items Vault saw.

For a missed drop, select the run in **Maps → Correct loot**. Choose the item and quantity, then confirm **Add loot**. Additions use a matching recent withdrawal from the last receipt if available, otherwise current exchange prices. Vault stores additions separately from scans. Select an addition and click **Undo selected** to reverse it. Session chart timing for manual additions is approximate.

On **Maps**, select a run and click **Set strategy** to group it with other maps. **Compare strategies** ranks groups in the current league by loot per hour using total map time. Untagged runs are grouped by map name. The comparison also shows map count, average time and loot per map. Open **History → Compare** for the same report. Deleting a session removes its receipt and strategy labels.

## Inventory and Changes tabs

**Inventory** shows the last observed contents and value of the bag. Items that contributed to this session’s loot stay in the list with a zero quantity after you deposit them. The Deposited and Withdrew columns show quantities moved during the session. The footer values deposits at current prices. This includes transfers of starting items and redeposits, which do not add to loot. Search filters this list.

Vault checks the bag more frequently during transfers. A recognized stack followed by a visibly empty slot can confirm a fast deposit. Tooltips, an unobserved bag or closing the stash too quickly can still hide transfers. For best results leave the bag visible briefly before and after the batch.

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
