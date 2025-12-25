# New Features Guide

This document describes all the new features added to the Linux Configuration Backup Tool.

## 1. Dry-Run Mode 🔍

Preview what would be backed up or restored without actually making changes.

### Usage

**Preview backup:**
```bash
sudo python3 backup_config.py backup --dry-run
```

**Preview restore:**
```bash
sudo python3 backup_config.py restore --all --dry-run
sudo python3 backup_config.py restore --file /etc/bluetooth/main.conf --dry-run
```

### Benefits
- ✅ Safety: See changes before executing
- ✅ Debugging: Understand what the tool will do
- ✅ Planning: Estimate backup size and time

### Example Output
```
🔍 DRY-RUN MODE: No files will be modified
--------------------------------------------------------------------------------
Package manager detected: dpkg
Scanning for configuration files...
Found 45 file(s) to check...

Backing up 3 file(s)...
[DRY-RUN] Would backup: /etc/bluetooth/main.conf (modified from package bluez)
[DRY-RUN] Would backup: /etc/systemd/network/20-wired.network (modified from package systemd)
[DRY-RUN] Would backup: ~/.config/bluetooth/main.conf (user configuration file)

[DRY-RUN] Would backup 3 file(s), skip 42 file(s)
```

## 2. Backup Verification ✅

Verify that your backups are valid and files can be restored.

### Usage

```bash
python3 backup_config.py verify
```

### What It Checks
- ✅ Backup files exist on disk
- ✅ File hashes match metadata (no corruption)
- ✅ All backed up files are accessible

### Example Output
```
Verifying backup integrity...
--------------------------------------------------------------------------------
✓ Verified: 15
❌ Errors: 0
⚠ Missing: 0

Verification complete:
  ✓ Verified: 15
```

### When to Use
- After creating backups
- Before restoring files
- Periodically to check backup health
- After moving/copying backup directory

## 3. Diff/Compare View 📝

See differences between current files and backed up versions.

### Usage

**Compare single file:**
```bash
python3 backup_config.py diff --file /etc/bluetooth/main.conf
```

**Compare all files:**
```bash
python3 backup_config.py diff --all
```

### Example Output
```
📝 Differences in /etc/bluetooth/main.conf:
--------------------------------------------------------------------------------
--- backup: /home/user/.config_backup/files/etc/bluetooth/main.conf
+++ current: /etc/bluetooth/main.conf
@@ -10,7 +10,7 @@
 # AutoEnable=true
 AutoEnable=true

-[Policy]
+[Policy]
 # AutoConnect=true
 AutoConnect=true
 # ReconnectAttempts=7
--------------------------------------------------------------------------------
```

### Benefits
- ✅ See exactly what changed
- ✅ Understand what will be restored
- ✅ Review modifications before restoring

## 4. System Information Capture 💻

Automatically captures system information for recovery context.

### What's Captured
- OS version and distribution
- Kernel version
- Hostname
- Package manager type
- Installed packages count
- Timestamp

### Location
Stored in: `~/.config_backup/system_info.json`

### Example
```json
[
  {
    "timestamp": "2024-01-15T10:30:00",
    "hostname": "my-laptop",
    "system": {
      "NAME": "Ubuntu",
      "VERSION": "22.04.3 LTS",
      "ID": "ubuntu"
    },
    "packages": {
      "manager": "dpkg",
      "installed_count": 2341
    }
  }
]
```

### Benefits
- ✅ Know what system the backup came from
- ✅ Verify compatibility before restore
- ✅ Track system changes over time

### Disable
Set in `backup_config.json`:
```json
{
  "capture_system_info": false
}
```

## 5. Backup History 📅

View all backup timestamps and restore from specific points in time.

### Usage

```bash
python3 backup_config.py history
```

### Example Output
```
Backup History (5 entries):
--------------------------------------------------------------------------------
1. 2024-01-15 14:30:00
   Files backed up: 3 / 45

2. 2024-01-14 10:15:00
   Files backed up: 5 / 45

3. 2024-01-13 09:00:00
   Files backed up: 2 / 45
```

### Benefits
- ✅ Track backup frequency
- ✅ See backup activity over time
- ✅ Identify when files were last backed up

## 6. Export/Import 📦

Create portable backup archives for sharing or migration.

### Export Backup

**Usage:**
```bash
python3 backup_config.py export --output my-backup.tar.gz
```

**What's Included:**
- All backed up files
- Backup metadata
- System information
- Configuration file

**Example:**
```bash
$ python3 backup_config.py export --output backup-2024-01-15.tar.gz
Exporting backup to backup-2024-01-15.tar.gz...
✓ Export complete: backup-2024-01-15.tar.gz (2.34 MB)
```

### Import Backup

**Usage:**
```bash
# Replace existing backup
python3 backup_config.py import --input backup.tar.gz

# Merge with existing backup
python3 backup_config.py import --input backup.tar.gz --merge
```

**Replace Mode:**
- Replaces all existing backups
- Use when restoring to a clean system

**Merge Mode:**
- Combines with existing backups
- Preserves both old and new backups
- Useful for consolidating backups

### Use Cases
- ✅ Share backups between systems
- ✅ Archive backups for long-term storage
- ✅ Migrate backups to new system
- ✅ Create backup snapshots

### Example Workflow

```bash
# On source system
python3 backup_config.py backup
python3 backup_config.py export --output my-configs.tar.gz

# Transfer to new system
scp my-configs.tar.gz new-system:~/

# On new system
python3 backup_config.py import --input my-configs.tar.gz
python3 backup_config.py restore --all
```

## Command Reference

### All Commands

```bash
# Backup
python3 backup_config.py backup [--force] [--dry-run] [--no-package-check]

# Restore
python3 backup_config.py restore --all [--dry-run]
python3 backup_config.py restore --file PATH [--dry-run]

# Status & Info
python3 backup_config.py status
python3 backup_config.py list
python3 backup_config.py history

# Verification & Comparison
python3 backup_config.py verify
python3 backup_config.py diff --file PATH
python3 backup_config.py diff --all

# Export/Import
python3 backup_config.py export --output FILE.tar.gz
python3 backup_config.py import --input FILE.tar.gz [--merge]
```

## Best Practices

1. **Always use --dry-run first** - Preview changes before executing
2. **Verify backups regularly** - Run `verify` after backups
3. **Use diff before restore** - See what will change
4. **Export important backups** - Create archives for safekeeping
5. **Check history** - Monitor backup activity
6. **Review system info** - Know your backup context

## Troubleshooting

### Dry-run shows unexpected files
- Check package detection: `status` command
- Review `backup_config.json` paths
- Use `--no-package-check` to see all files

### Verification fails
- Check file permissions
- Verify backup directory is accessible
- Re-run backup if files are missing

### Diff shows no differences
- File matches backup exactly
- File may have been restored already
- Check file modification time

### Import fails
- Verify archive is not corrupted
- Check disk space
- Ensure backup directory is writable

## Summary

All requested features have been implemented:

✅ **Dry-Run Mode** - Preview changes safely
✅ **Backup Verification** - Ensure backups are valid
✅ **Diff/Compare** - See what changed
✅ **System Info Capture** - Recovery context
✅ **Backup History** - Track backups over time
✅ **Export/Import** - Portable backups

The tool is now production-ready with comprehensive safety and verification features!


