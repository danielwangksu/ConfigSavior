# Package Detection Feature

## Overview

The Linux Configuration Backup Tool includes intelligent package detection to only backup configuration files that you've actually modified. This prevents backing up default package files that can be easily restored from your package manager.

## How It Works

### 1. Package Manager Detection

The tool automatically detects which package manager your system uses:

- **dpkg** - Debian, Ubuntu, and derivatives
- **rpm** - RedHat, Fedora, CentOS, openSUSE
- **pacman** - Arch Linux and derivatives
- **apk** - Alpine Linux
- **portage** - Gentoo Linux
- **zypper** - openSUSE

### 2. File Ownership Checking

For each configuration file, the tool:

1. Checks if the file belongs to a package
2. Verifies if that package is installed
3. Determines if the file has been modified from the package version

### 3. Backup Decision Logic

Files are backed up if they meet **any** of these criteria:

- ✅ **User-created**: Not owned by any package
- ✅ **Modified from package**: Belongs to installed package but has been modified
- ✅ **User home directory**: Always backed up (even if owned by package)
- ✅ **Config directory**: Files in `/etc/` that belong to packages (conservative approach)

Files are **skipped** if:

- ❌ **Package not installed**: File belongs to a package that isn't installed
- ❌ **Unchanged from package**: File matches the package version exactly

## Examples

### Example 1: Modified Package Config

```bash
# File: /etc/bluetooth/main.conf
# Package: bluez
# Status: Package installed, file modified
# Result: ✅ BACKED UP
```

### Example 2: Unchanged Package Config

```bash
# File: /etc/ssh/sshd_config
# Package: openssh-server
# Status: Package installed, file unchanged
# Result: ❌ SKIPPED (can restore from package)
```

### Example 3: User-Created Config

```bash
# File: /etc/nginx/conf.d/my-site.conf
# Package: None
# Status: User-created file
# Result: ✅ BACKED UP
```

### Example 4: Package Not Installed

```bash
# File: /etc/apache2/apache2.conf
# Package: apache2
# Status: Package not installed
# Result: ❌ SKIPPED (doesn't exist on your system)
```

## Package Manager Specifics

### dpkg (Debian/Ubuntu)

- Uses `dpkg -S` to find package ownership
- Uses `dpkg-query` to check if package is installed
- Uses `dpkg --verify` to check for modifications
- Optional: Uses `debsums` if available for more accurate checking

### rpm (RedHat/Fedora/CentOS)

- Uses `rpm -qf` to find package ownership
- Uses `rpm -q` to verify package installation
- Uses `rpm -V` to check for file modifications

### pacman (Arch)

- Uses `pacman -Qo` to find package ownership
- Uses `pacman -Qkk` to verify file integrity and detect modifications

### apk (Alpine)

- Uses `apk info -W` to find package ownership
- Limited modification detection (assumes files may be modified)

## Disabling Package Detection

If you want to backup all files regardless of package ownership:

```bash
sudo python3 backup_config.py backup --no-package-check
```

This is useful if:
- You want to backup everything for a complete snapshot
- Package detection isn't working correctly on your system
- You're backing up to a different distribution

## Troubleshooting

### "Package manager not detected"

If no package manager is detected, the tool will:
- Still function normally
- Back up all files (conservative approach)
- Show a warning message

### "File modification status unknown"

Some package managers can't always determine if a file is modified. In these cases:
- Files in `/etc/` are backed up (conservative)
- Other files are skipped (safe)

### Performance

Package detection adds some overhead:
- First run: May be slower as it queries package databases
- Subsequent runs: Uses caching for faster performance
- Typical overhead: 10-30% slower than without package checking

## Best Practices

1. **Use package detection by default** - It keeps backups clean and focused
2. **Review skipped files** - Check `status` output to see what's being skipped
3. **Manual override** - Use `--no-package-check` if you need everything
4. **Regular backups** - Package detection works best with regular backups

## Advanced: Custom Package Detection

The tool can be extended to support additional package managers or custom detection logic. See the `PackageManager` class in `backup_config.py` for implementation details.

