# Linux Configuration Backup Tool

A comprehensive Python tool to automatically back up and restore your Linux configuration files. Perfect for recovering your system settings after a crash or when setting up a new system.

## Features

- **Smart Package Detection**: Automatically detects installed packages and only backs up modified configuration files
- **Multi-Package Manager Support**: Works with dpkg (Debian/Ubuntu), rpm (RedHat/Fedora), pacman (Arch), apk (Alpine), and more
- **Automatic Detection**: Tracks modified configuration files using SHA256 hashing
- **Comprehensive Coverage**: Pre-configured to backup common Linux config locations
- **Git Integration**: Optional git repository for version history
- **Selective Restore**: Restore individual files or all files at once
- **Safe Restore**: Automatically backs up existing files before overwriting
- **Dry-Run Mode**: Preview changes before executing (safety feature)
- **Backup Verification**: Verify backup integrity and detect corruption
- **Diff View**: See differences between current and backed up files
- **Backup History**: View all backup timestamps and restore from specific points
- **Export/Import**: Create portable backup archives for sharing or migration
- **System Info Capture**: Automatically captures system information for recovery context
- **Customizable**: Easy to add/remove paths via JSON configuration

## Installation

1. Clone or download this repository
2. Make the script executable:
   ```bash
   chmod +x backup_config.py
   ```

3. (Optional) Install globally:
   ```bash
   sudo cp backup_config.py /usr/local/bin/linux-config-backup
   sudo chmod +x /usr/local/bin/linux-config-backup
   ```

## Quick Start

### First Backup

```bash
sudo python3 backup_config.py backup
```

This will:
- Detect your package manager (dpkg, rpm, pacman, etc.)
- Scan all configured paths for configuration files
- Check which files belong to installed packages
- Only back up files that are:
  - Modified from their package version, OR
  - Not owned by any package (user-created), OR
  - User configuration files in home directory
- Create a backup directory at `~/.config_backup/`
- Capture system information for recovery context
- Initialize a git repository (if git is available)

**Note**: Use `sudo` for system files that require root access.

### Preview Changes (Dry-Run)

See what would be backed up without actually doing it:
```bash
sudo python3 backup_config.py backup --dry-run
```

Preview what would be restored:
```bash
sudo python3 backup_config.py restore --all --dry-run
```

### Check Status

```bash
python3 backup_config.py status
```

Shows:
- Total files tracked
- Modified files needing backup
- Number of files already backed up

### List Backed Up Files

```bash
python3 backup_config.py list
```

### Restore Files

Restore a specific file:
```bash
sudo python3 backup_config.py restore --file /etc/bluetooth/main.conf
```

Restore all files:
```bash
sudo python3 backup_config.py restore --all
```

### Verify Backup Integrity

Check if backups are valid:
```bash
python3 backup_config.py verify
```

### View Differences

See what changed between current and backed up versions:
```bash
python3 backup_config.py diff --file /etc/bluetooth/main.conf
python3 backup_config.py diff --all  # Show all differences
```

### View Backup History

See all backup timestamps:
```bash
python3 backup_config.py history
```

### Export/Import Backups

Export backup to archive:
```bash
python3 backup_config.py export --output my-backup.tar.gz
```

Import backup from archive:
```bash
python3 backup_config.py import --input my-backup.tar.gz
python3 backup_config.py import --input my-backup.tar.gz --merge  # Merge with existing
```

### Force Backup

Backup all files even if unchanged:
```bash
sudo python3 backup_config.py backup --force
```

### Disable Package Checking

If you want to backup all files regardless of package ownership:
```bash
sudo python3 backup_config.py backup --no-package-check
```

## Configuration

Edit `backup_config.json` to customize what gets backed up:

```json
{
  "backup_paths": [
    "/etc/bluetooth/",
    "/etc/systemd/network/",
    "~/.config/bluetooth/",
    "/etc/default/grub",
    "/etc/fstab"
  ],
  "exclude_patterns": [
    "*.tmp",
    "*.log"
  ],
  "use_git": true,
  "auto_backup": true
}
```

### Common Configuration Locations

The tool is pre-configured to backup:

- **Network**: `/etc/network/`, `/etc/netplan/`, `/etc/systemd/network/`
- **Bluetooth**: `/etc/bluetooth/`, `~/.config/bluetooth/`
- **Boot**: `/etc/default/grub`, `/boot/grub/`
- **System**: `/etc/fstab`, `/etc/hosts`, `/etc/hostname`
- **User Configs**: `~/.bashrc`, `~/.zshrc`, `~/.vimrc`, etc.
- **Systemd**: `/etc/systemd/system/`, `/etc/systemd/user/`
- **SSH**: `~/.ssh/config`, `~/.ssh/authorized_keys`
- **Package Managers**: `/etc/apt/`, `/etc/pacman.d/`, etc.
- **And many more...**

## How Package Detection Works

The tool intelligently determines which files to backup:

1. **Detects Package Manager**: Automatically identifies your system's package manager
2. **Checks Package Ownership**: For each config file, checks if it belongs to an installed package
3. **Verifies Modifications**: Only backs up files that have been modified from their package version
4. **User Files**: Always backs up files in your home directory and files not owned by packages

**Example:**
- `/etc/bluetooth/main.conf` belongs to package `bluez`
- If `bluez` is installed and the file is modified → **Backed up** ✓
- If `bluez` is installed but file is unchanged → **Skipped** (can be restored from package)
- If `bluez` is not installed → **Skipped** (file doesn't exist on your system)

## Use Cases

### Wake on LAN Configuration

If you've configured Wake on LAN, the tool will backup:
- `/etc/systemd/network/` - Network interface configurations (if modified)
- `/etc/netplan/` - Netplan configurations (Ubuntu, if modified)
- `/etc/network/interfaces` - Traditional network config (if modified)

The tool only backs these up if:
- The relevant packages are installed, AND
- You've modified the configuration files

### Bluetooth Mouse (Dual Boot Windows/Ubuntu)

For Bluetooth mouse configurations that work across dual boot:
- `/etc/bluetooth/main.conf` - Bluetooth daemon settings (if modified from `bluez` package)
- `/etc/bluetooth/bluetooth.conf` - Additional Bluetooth config (if modified)
- `~/.config/bluetooth/` - User-specific Bluetooth settings (always backed up)
- `/etc/udev/rules.d/` - udev rules for device recognition (if modified)

### System Recovery

After a system crash or fresh install:
1. Run `python3 backup_config.py restore --all`
2. Or selectively restore specific files
3. Reboot and your configurations are back!

## Backup Location

By default, backups are stored in `~/.config_backup/`:
- `files/` - Actual backed up files (mirrors original structure)
- `backup_metadata.json` - Tracking information (hashes, timestamps)
- `.git/` - Git repository for version history (if enabled)

Change the backup location:
```bash
python3 backup_config.py backup --backup-dir /path/to/backup
```

## Git Integration

The tool automatically initializes a git repository in the backup directory. This gives you:
- Version history of all changes
- Easy rollback to previous versions
- Ability to push backups to a remote repository

To disable git:
```json
{
  "use_git": false
}
```

## Automation

### Cron Job

Add to crontab for automatic daily backups:
```bash
crontab -e
```

Add:
```
0 2 * * * /usr/bin/python3 /path/to/backup_config.py backup
```

### Systemd Timer

Create `/etc/systemd/system/config-backup.service`:
```ini
[Unit]
Description=Linux Configuration Backup
After=network.target

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /path/to/backup_config.py backup
User=root
```

Create `/etc/systemd/system/config-backup.timer`:
```ini
[Unit]
Description=Run config backup daily
Requires=config-backup.service

[Timer]
OnCalendar=daily
Persistent=true

[Install]
WantedBy=timers.target
```

Enable:
```bash
sudo systemctl enable config-backup.timer
sudo systemctl start config-backup.timer
```

## Troubleshooting

### Permission Errors

Some files require root access. Run with sudo:
```bash
sudo python3 backup_config.py backup
```

### File Not Found

If a configured path doesn't exist, the tool will skip it with a warning. This is normal for optional configurations.

### Restore Permission Issues

Restoring system files may require root:
```bash
sudo python3 backup_config.py restore --file /etc/bluetooth/main.conf
```

## Examples

### Backup Specific Configuration

Add to `backup_config.json`:
```json
{
  "backup_paths": [
    "/etc/bluetooth/main.conf",
    "/etc/systemd/network/20-wired.network"
  ]
}
```

### Exclude Large Directories

Add to `backup_config.json`:
```json
{
  "exclude_patterns": [
    "*.cache",
    "*.log",
    "node_modules/"
  ]
}
```

## Security Notes

- **SSH Keys**: The tool backs up SSH config but NOT private keys by default. Review `~/.ssh/` carefully.
- **Sensitive Data**: Be cautious backing up files containing passwords or API keys.
- **Backup Location**: Consider encrypting the backup directory for sensitive configurations.

## License

This tool is provided as-is for personal use. Modify and distribute freely.

## Contributing

Feel free to:
- Add more default backup paths
- Improve error handling
- Add features like encryption
- Create installation packages

## Support

For issues or questions:
1. Check the configuration file format
2. Verify file permissions
3. Review error messages in the output

