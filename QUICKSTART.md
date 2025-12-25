# Quick Start Guide

## Installation

1. **Download the tool:**
   ```bash
   cd ~/Documents/Archives/linuxconfigbackup
   ```

2. **Make it executable:**
   ```bash
   chmod +x backup_config.py
   ```

3. **Run your first backup:**
   ```bash
   sudo python3 backup_config.py backup
   ```
   (Use `sudo` because some config files require root access)

   The tool will:
   - Detect your package manager (dpkg/rpm/pacman/etc.)
   - Scan for configuration files
   - Only backup files from **installed packages** that you've **modified**
   - Always backup user-created configs in your home directory

## Common Use Cases

### 1. Wake on LAN Configuration

If you've configured Wake on LAN, these files are automatically backed up:
- `/etc/systemd/network/*.network` - Network interface settings
- `/etc/netplan/*.yaml` - Netplan configurations (Ubuntu)
- `/etc/network/interfaces` - Traditional network config

**To restore after system crash:**
```bash
sudo python3 backup_config.py restore --file /etc/systemd/network/20-wired.network
```

### 2. Bluetooth Mouse (Dual Boot Windows/Ubuntu)

For Bluetooth mouse that works across both operating systems, these are backed up:
- `/etc/bluetooth/main.conf` - Bluetooth daemon configuration
- `/etc/bluetooth/bluetooth.conf` - Additional Bluetooth settings
- `~/.config/bluetooth/` - User-specific Bluetooth configs
- `/etc/udev/rules.d/` - Device recognition rules

**To restore:**
```bash
sudo python3 backup_config.py restore --file /etc/bluetooth/main.conf
sudo python3 backup_config.py restore --file /etc/udev/rules.d/50-bluetooth.rules
```

### 3. Complete System Recovery

After a fresh install or system crash:
```bash
sudo python3 backup_config.py restore --all
```

## Daily Usage

### Check what needs backing up:
```bash
python3 backup_config.py status
```

This shows:
- Package manager detected
- Files that will be backed up (installed & modified)
- Files skipped (not installed or unchanged from package)

### Backup only modified files:
```bash
sudo python3 backup_config.py backup
```

### Backup everything (even unchanged):
```bash
sudo python3 backup_config.py backup --force
```

### List all backed up files:
```bash
python3 backup_config.py list
```

## Customization

Edit `backup_config.json` to add your own paths:

```json
{
  "backup_paths": [
    "/etc/bluetooth/main.conf",
    "/etc/systemd/network/",
    "/etc/default/grub",
    "/etc/fstab",
    "/path/to/your/custom/config"
  ]
}
```

## Automation

### Option 1: Cron Job (Simple)

```bash
crontab -e
```

Add:
```
0 2 * * * /usr/bin/python3 /path/to/backup_config.py backup
```

### Option 2: Systemd Timer (Recommended)

1. Copy service files:
   ```bash
   sudo cp systemd-examples/config-backup.service /etc/systemd/system/
   sudo cp systemd-examples/config-backup.timer /etc/systemd/system/
   ```

2. Edit the service file to set correct paths:
   ```bash
   sudo nano /etc/systemd/system/config-backup.service
   ```
   Change `/path/to/backup_config.py` to your actual path

3. Enable and start:
   ```bash
   sudo systemctl enable config-backup.timer
   sudo systemctl start config-backup.timer
   ```

4. Check status:
   ```bash
   sudo systemctl status config-backup.timer
   ```

## Backup Location

Backups are stored in `~/.config_backup/` by default.

To change:
```bash
python3 backup_config.py backup --backup-dir /path/to/backup
```

## Package Detection

The tool automatically:
- Detects your package manager (dpkg, rpm, pacman, etc.)
- Checks if config files belong to installed packages
- Only backs up files you've modified from package defaults
- Always backs up user-created configs

**To disable package checking:**
```bash
sudo python3 backup_config.py backup --no-package-check
```

## New Features

### Dry-Run Mode (Safety First!)
Always preview changes before executing:
```bash
sudo python3 backup_config.py backup --dry-run
sudo python3 backup_config.py restore --all --dry-run
```

### Backup Verification
Ensure your backups are valid:
```bash
python3 backup_config.py verify
```

### View Differences
See what changed:
```bash
python3 backup_config.py diff --file /path/to/config
python3 backup_config.py diff --all
```

### Export/Import
Create portable backups:
```bash
# Export
python3 backup_config.py export --output backup.tar.gz

# Import
python3 backup_config.py import --input backup.tar.gz
```

### Backup History
View all backup timestamps:
```bash
python3 backup_config.py history
```

## Tips

1. **Always use --dry-run first** - Preview changes before executing
2. **Verify backups regularly** - Run `verify` to ensure backups are valid
3. **Use diff before restore** - See what will change before restoring
4. **Export important backups** - Create archives for long-term storage
5. **First backup is smart** - Only backs up files from installed packages that you've modified. Much faster and cleaner!

2. **Use git for version history** - The tool automatically creates a git repo. You can:
   ```bash
   cd ~/.config_backup
   git log
   git show <commit>
   ```

3. **Backup to external drive** - Point backup-dir to external drive:
   ```bash
   python3 backup_config.py backup --backup-dir /media/external/config_backup
   ```

4. **Cloud sync** - Sync `~/.config_backup/` with cloud storage (Dropbox, Google Drive, etc.)

## Troubleshooting

**Permission denied:**
- Use `sudo` for system files
- Check file permissions

**File not found:**
- Normal for optional configs
- Tool will skip missing files

**Restore fails:**
- Ensure you have write permissions
- Use `sudo` for system files
- Check if parent directories exist

