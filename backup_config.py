#!/usr/bin/env python3
"""
Linux Configuration Backup Tool
Automatically backs up modified Linux configuration files for easy recovery.
"""

import os
import shutil
import json
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Set, Optional, Tuple
import argparse
import re

class PackageManager:
    """Detect and interact with Linux package managers."""

    def __init__(self):
        self.pm_type = self._detect_package_manager()
        self.package_cache = {}  # Cache package ownership queries

    def _detect_package_manager(self) -> Optional[str]:
        """Detect which package manager is available on the system."""
        # Check for dpkg (Debian/Ubuntu)
        if shutil.which("dpkg"):
            return "dpkg"
        # Check for rpm (RedHat/Fedora/CentOS)
        elif shutil.which("rpm"):
            return "rpm"
        # Check for pacman (Arch)
        elif shutil.which("pacman"):
            return "pacman"
        # Check for apk (Alpine)
        elif shutil.which("apk"):
            return "apk"
        # Check for portage (Gentoo)
        elif shutil.which("emerge"):
            return "portage"
        # Check for zypper (openSUSE)
        elif shutil.which("zypper"):
            return "zypper"
        return None

    def get_package_for_file(self, filepath: Path) -> Optional[Tuple[str, bool]]:
        """
        Get the package that owns a file.
        Returns: (package_name, is_installed) or None if not owned by a package.
        """
        if not self.pm_type:
            return None

        file_str = str(filepath)

        # Check cache first
        if file_str in self.package_cache:
            return self.package_cache[file_str]

        result = None

        try:
            if self.pm_type == "dpkg":
                result = self._dpkg_get_package(filepath)
            elif self.pm_type == "rpm":
                result = self._rpm_get_package(filepath)
            elif self.pm_type == "pacman":
                result = self._pacman_get_package(filepath)
            elif self.pm_type == "apk":
                result = self._apk_get_package(filepath)
            elif self.pm_type == "portage":
                result = self._portage_get_package(filepath)
            elif self.pm_type == "zypper":
                result = self._zypper_get_package(filepath)
        except Exception as e:
            # Silently fail - file might not be owned by a package
            pass

        self.package_cache[file_str] = result
        return result

    def _dpkg_get_package(self, filepath: Path) -> Optional[Tuple[str, bool]]:
        """Get package for file using dpkg (Debian/Ubuntu)."""
        try:
            result = subprocess.run(
                ["dpkg", "-S", str(filepath)],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0 and result.stdout:
                # Output format: "package: /path/to/file"
                package = result.stdout.split(':')[0].strip()
                # Check if package is installed
                check = subprocess.run(
                    ["dpkg-query", "-W", "-f=${Status}", package],
                    capture_output=True,
                    text=True
                )
                is_installed = "installed" in check.stdout
                return (package, is_installed)
        except Exception:
            pass
        return None

    def _rpm_get_package(self, filepath: Path) -> Optional[Tuple[str, bool]]:
        """Get package for file using rpm (RedHat/Fedora/CentOS)."""
        try:
            result = subprocess.run(
                ["rpm", "-qf", str(filepath)],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0 and result.stdout:
                package = result.stdout.strip()
                # Check if package is installed
                check = subprocess.run(
                    ["rpm", "-q", package],
                    capture_output=True,
                    text=True
                )
                is_installed = check.returncode == 0
                return (package, is_installed)
        except Exception:
            pass
        return None

    def _pacman_get_package(self, filepath: Path) -> Optional[Tuple[str, bool]]:
        """Get package for file using pacman (Arch)."""
        try:
            result = subprocess.run(
                ["pacman", "-Qo", str(filepath)],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0 and result.stdout:
                # Output format: "/path/to/file is owned by package version"
                match = re.search(r'is owned by (\S+)', result.stdout)
                if match:
                    package = match.group(1)
                    return (package, True)  # If pacman -Qo succeeds, package is installed
        except Exception:
            pass
        return None

    def _apk_get_package(self, filepath: Path) -> Optional[Tuple[str, bool]]:
        """Get package for file using apk (Alpine)."""
        try:
            result = subprocess.run(
                ["apk", "info", "-W", str(filepath)],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0 and result.stdout:
                package = result.stdout.strip()
                return (package, True)
        except Exception:
            pass
        return None

    def _portage_get_package(self, filepath: Path) -> Optional[Tuple[str, bool]]:
        """Get package for file using portage (Gentoo)."""
        try:
            result = subprocess.run(
                ["equery", "belongs", str(filepath)],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0 and result.stdout:
                package = result.stdout.strip()
                return (package, True)
        except Exception:
            pass
        return None

    def _zypper_get_package(self, filepath: Path) -> Optional[Tuple[str, bool]]:
        """Get package for file using zypper (openSUSE)."""
        try:
            result = subprocess.run(
                ["rpm", "-qf", str(filepath)],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0 and result.stdout:
                package = result.stdout.strip()
                return (package, True)
        except Exception:
            pass
        return None

    def is_file_modified_from_package(self, filepath: Path) -> Optional[bool]:
        """
        Check if a file has been modified from its package version.
        Returns: True if modified, False if unchanged, None if not owned by package or can't check.
        """
        package_info = self.get_package_for_file(filepath)
        if not package_info:
            return None  # Not owned by a package

        package_name, is_installed = package_info
        if not is_installed:
            return None  # Package not installed

        try:
            if self.pm_type == "dpkg":
                return self._dpkg_is_modified(filepath, package_name)
            elif self.pm_type == "rpm":
                return self._rpm_is_modified(filepath, package_name)
            elif self.pm_type == "pacman":
                return self._pacman_is_modified(filepath, package_name)
            elif self.pm_type == "apk":
                return self._apk_is_modified(filepath, package_name)
        except Exception:
            pass

        return None

    def _dpkg_is_modified(self, filepath: Path, package: str) -> Optional[bool]:
        """Check if file is modified using dpkg (Debian/Ubuntu)."""
        try:
            # Get conffiles for the package
            result = subprocess.run(
                ["dpkg-query", "-W", "-f=${Conffiles}", package],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode != 0:
                return None

            # Parse conffiles output
            # Format: " /path/to/file md5sum"
            file_str = str(filepath)
            for line in result.stdout.strip().split('\n'):
                if not line.strip():
                    continue
                parts = line.split()
                if len(parts) >= 2:
                    conf_path = parts[0]
                    if conf_path == file_str:
                        # File is tracked as a conffile
                        # Check if it's been modified
                        check_result = subprocess.run(
                            ["dpkg", "--verify", package],
                            capture_output=True,
                            text=True
                        )
                        # If verify shows the file, it's been modified
                        if file_str in check_result.stdout:
                            return True
                        return False

            # Not a conffile, check if it exists in package
            # Use debsums if available for more accurate checking
            debsums_result = subprocess.run(
                ["debsums", "-c", package],
                capture_output=True,
                text=True,
                check=False
            )
            if debsums_result.returncode == 0:
                if file_str in debsums_result.stdout:
                    return True

            # Fallback: if file is in package, assume it might be modified
            # We'll be conservative and return True to be safe
            return True
        except Exception:
            pass
        return None

    def _rpm_is_modified(self, filepath: Path, package: str) -> Optional[bool]:
        """Check if file is modified using rpm (RedHat/Fedora/CentOS)."""
        try:
            # Use rpm -V to verify package files
            result = subprocess.run(
                ["rpm", "-V", package],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0:
                # If file appears in verification output, it's modified
                file_str = str(filepath)
                for line in result.stdout.split('\n'):
                    if file_str in line or filepath.name in line:
                        return True
                return False
        except Exception:
            pass
        return None

    def _pacman_is_modified(self, filepath: Path, package: str) -> Optional[bool]:
        """Check if file is modified using pacman (Arch)."""
        try:
            # Use pacman -Qkk to check package integrity
            result = subprocess.run(
                ["pacman", "-Qkk", package],
                capture_output=True,
                text=True,
                check=False
            )
            if result.returncode == 0:
                file_str = str(filepath)
                # If file appears in output, it's been modified
                if file_str in result.stdout:
                    return True
                return False
        except Exception:
            pass
        return None

    def _apk_is_modified(self, filepath: Path, package: str) -> Optional[bool]:
        """Check if file is modified using apk (Alpine)."""
        # Alpine doesn't have a direct way to check this
        # We'll assume files are potentially modified
        return True


class ConfigBackup:
    def __init__(self, backup_dir: str = None, check_packages: bool = True, verbose: bool = False):
        # Handle sudo case: if running as root but backup_dir not specified, use original user's home
        if backup_dir is None:
            # Check if we're running as root (sudo)
            if os.geteuid() == 0:  # Running as root
                # Try to get the original user from SUDO_USER environment variable
                original_user = os.environ.get('SUDO_USER')
                if original_user:
                    import pwd
                    try:
                        user_info = pwd.getpwnam(original_user)
                        home_dir = user_info.pw_dir
                        default_backup = Path(home_dir) / ".config_backup"
                        if verbose:
                            print(f"Running as root (sudo). Using original user's home: {home_dir}")
                    except KeyError:
                        default_backup = Path(os.path.expanduser("~/.config_backup"))
                else:
                    # No SUDO_USER, but we're root - warn and use root's home
                    default_backup = Path("/root/.config_backup")
                    if verbose:
                        print("Warning: Running as root. Backup will be stored in /root/.config_backup")
                        print("  Consider using --backup-dir to specify a different location")
            else:
                default_backup = Path(os.path.expanduser("~/.config_backup"))
            self.backup_dir = Path(backup_dir or default_backup)
        else:
            self.backup_dir = Path(backup_dir)

        self.verbose = verbose

        # Create backup directory with error handling
        try:
            if not self.backup_dir.exists():
                if self.verbose:
                    print(f"Creating backup directory: {self.backup_dir}")
                self.backup_dir.mkdir(parents=True, exist_ok=True)
            else:
                if self.verbose:
                    print(f"Using existing backup directory: {self.backup_dir}")

            if not self.backup_dir.exists():
                raise OSError(f"Failed to create backup directory: {self.backup_dir}")

            if self.verbose:
                print(f"✓ Backup directory ready: {self.backup_dir}")
        except (OSError, PermissionError) as e:
            print(f"Error: Cannot create backup directory {self.backup_dir}")
            print(f"  Reason: {e}")
            print(f"  Please check permissions or specify a different directory with --backup-dir")
            raise

        self.metadata_file = self.backup_dir / "backup_metadata.json"
        self.config_file = Path(__file__).parent / "backup_config.json"
        self.metadata = self._load_metadata()
        self.backup_config = self._load_backup_config()
        self.check_packages = check_packages
        self.package_manager = PackageManager() if check_packages else None

    def _load_metadata(self) -> Dict:
        """Load backup metadata tracking file hashes and timestamps."""
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r') as f:
                return json.load(f)
        return {
            "files": {},
            "backups": []
        }

    def _save_metadata(self):
        """Save backup metadata to disk."""
        with open(self.metadata_file, 'w') as f:
            json.dump(self.metadata, f, indent=2)

    def _load_backup_config(self) -> Dict:
        """Load configuration file specifying what to backup."""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                return json.load(f)
        return self._get_default_config()

    def _get_default_config(self) -> Dict:
        """Get default backup configuration."""
        return {
            "backup_paths": [
                "/etc/network/interfaces",
                "/etc/netplan/",
                "/etc/systemd/network/",
                "/etc/bluetooth/",
                "~/.config/bluetooth/",
                "/etc/modprobe.d/",
                "/etc/default/grub",
                "/etc/fstab",
                "~/.bashrc",
                "~/.bash_aliases",
                "~/.profile",
                "~/.zshrc",
                "~/.vimrc",
                "~/.gitconfig",
                "/etc/udev/rules.d/",
                "/etc/X11/xorg.conf.d/",
                "~/.xprofile",
                "~/.xinitrc",
                "/etc/environment",
                "/etc/sysctl.conf",
                "/etc/sysctl.d/",
                "/etc/rc.local",
                "/etc/crontab",
                "~/.config/systemd/user/",
                "/etc/systemd/system/",
                "/etc/systemd/user/",
                "~/.ssh/config",
                "~/.ssh/authorized_keys",
                "/etc/hosts",
                "/etc/hostname",
                "/etc/resolv.conf",
                "/etc/apt/sources.list",
                "/etc/apt/sources.list.d/",
                "/etc/dpkg/dpkg.cfg",
                "/etc/apt/apt.conf.d/",
                "~/.local/share/applications/",
                "/etc/NetworkManager/",
                "/etc/wpa_supplicant/",
                "/etc/ufw/",
                "/etc/iptables/",
                "/etc/docker/daemon.json",
                "~/.docker/config.json",
                "/etc/nginx/",
                "/etc/apache2/",
                "/etc/mysql/",
                "/etc/postgresql/",
                "~/.config/autostart/",
                "/etc/pam.d/",
                "/etc/security/",
                "/etc/limits.conf",
                "/etc/sudoers.d/",
                "~/.gnupg/",
                "/etc/polkit-1/",
                "/etc/lightdm/",
                "/etc/gdm3/",
                "/etc/sddm.conf",
                "~/.xmonad/",
                "~/.i3/",
                "~/.i3status.conf",
                "~/.config/i3/",
                "~/.config/polybar/",
                "~/.config/rofi/",
                "~/.config/kitty/",
                "~/.config/alacritty/",
                "~/.tmux.conf",
                "~/.config/tmux/",
                "~/.config/nvim/",
                "~/.config/coc/",
                "~/.config/ranger/",
                "~/.config/fish/",
                "~/.config/powerline/",
                "~/.config/terminator/",
                "/etc/pulse/",
                "~/.config/pulse/",
                "/etc/alsa/",
                "~/.asoundrc",
                "/etc/modules",
                "/etc/modules-load.d/",
                "/etc/initramfs-tools/",
                "/etc/mkinitcpio.conf",
                "/etc/mkinitcpio.d/",
                "/boot/grub/grub.cfg",
                "/boot/grub/custom.cfg",
                "/etc/default/grub.d/",
                "/etc/grub.d/",
                "/etc/locale.conf",
                "/etc/locale.gen",
                "/etc/vconsole.conf",
                "/etc/X11/xorg.conf",
                "~/.Xresources",
                "~/.xmodmap",
                "~/.xsessionrc",
                "/etc/lightdm/lightdm.conf",
                "/etc/gdm3/custom.conf",
                "/etc/sddm.conf.d/",
                "~/.config/gtk-3.0/",
                "~/.config/gtk-4.0/",
                "~/.gtkrc-2.0",
                "~/.config/qt5ct/",
                "~/.config/qt6ct/",
                "/etc/fonts/",
                "~/.fonts/",
                "~/.local/share/fonts/",
                "/etc/fontconfig/",
                "~/.config/fontconfig/",
                "/etc/pacman.conf",
                "/etc/pacman.d/",
                "/etc/yaourt.conf",
                "/etc/pamac.conf",
                "/etc/paru.conf",
                "/etc/yay.conf",
                "/etc/portage/",
                "/etc/gentoo-release",
                "/etc/slackpkg/",
                "/etc/slapt-get/",
                "/etc/zypp/",
                "/etc/yum.conf",
                "/etc/yum.repos.d/",
                "/etc/dnf/dnf.conf",
                "/etc/dnf/modules.d/",
                "/etc/flatpak/",
                "~/.local/share/flatpak/",
                "/etc/snap/",
                "/etc/apparmor.d/",
                "/etc/selinux/",
                "/etc/fail2ban/",
                "/etc/logrotate.d/",
                "/etc/rsyslog.conf",
                "/etc/rsyslog.d/",
                "/etc/journald.conf",
                "/etc/systemd/journald.conf.d/",
                "/etc/timesyncd.conf",
                "/etc/systemd/timesyncd.conf.d/",
                "/etc/localtime",
                "/etc/timezone",
                "/etc/adjtime",
                "/etc/ntp.conf",
                "/etc/chrony.conf",
                "/etc/chrony.d/",
                "/etc/ntpsec/",
                "/etc/openntpd/",
                "/etc/tmpfiles.d/",
                "/etc/systemd/tmpfiles.d/",
                "/etc/fuse.conf",
                "/etc/mtab",
                "/etc/fstab.d/",
                "/etc/crypttab",
                "/etc/mdadm.conf",
                "/etc/lvm/",
                "/etc/multipath/",
                "/etc/iscsi/",
                "/etc/target/",
                "/etc/fcoe/",
                "/etc/fcnet/",
                "/etc/nfsmount.conf",
                "/etc/exports",
                "/etc/auto.master",
                "/etc/auto.*",
                "/etc/samba/",
                "/etc/cifs-utils/",
                "/etc/nfs-utils/",
                "/etc/ssh/sshd_config",
                "/etc/ssh/ssh_config",
                "/etc/ssh/moduli",
                "/etc/ssh/ssh_host_*",
                "/etc/ssl/openssl.cnf",
                "/etc/ssl/certs/",
                "/etc/ca-certificates/",
                "/etc/pki/",
                "/etc/ipsec.conf",
                "/etc/ipsec.secrets",
                "/etc/strongswan/",
                "/etc/wireguard/",
                "~/.config/wireguard/",
                "/etc/openvpn/",
                "~/.config/openvpn/",
                "/etc/tor/",
                "/etc/torrc",
                "~/.torrc",
                "/etc/proxychains.conf",
                "/etc/proxychains4.conf",
                "/etc/redsocks.conf",
                "/etc/privoxy/",
                "/etc/shadowsocks/",
                "/etc/v2ray/",
                "/etc/clash/",
                "/etc/trojan/",
                "/etc/trojan-go/",
                "/etc/naiveproxy/",
                "/etc/hysteria/",
                "/etc/kcptun/",
                "/etc/brook/",
                "/etc/snell/",
            ],
            "exclude_patterns": [
                "*.tmp",
                "*.bak",
                "*.swp",
                "*.cache",
                "*~",
                "*.log",
                "*.pid",
                "*.lock",
                ".git/",
                "node_modules/",
                "__pycache__/",
                "*.pyc",
                "*.pyo"
            ],
            "use_git": False,
            "auto_backup": False
        }

    def _calculate_hash(self, filepath: Path) -> str:
        """Calculate SHA256 hash of a file."""
        sha256 = hashlib.sha256()
        try:
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except (IOError, OSError):
            return ""

    def _expand_path(self, path: str) -> Path:
        """Expand user home directory and resolve path."""
        expanded = os.path.expanduser(path)
        return Path(expanded).resolve()

    def _is_excluded(self, filepath: Path) -> bool:
        """Check if file should be excluded from backup."""
        for pattern in self.backup_config.get("exclude_patterns", []):
            if pattern in str(filepath) or filepath.match(pattern):
                return True
        return False

    def _get_files_to_backup(self, verbose: bool = False) -> List[Path]:
        """Get list of files that need to be backed up."""
        files_to_backup = []
        backup_paths = self.backup_config.get("backup_paths", [])
        total_paths = len(backup_paths)

        for idx, path_str in enumerate(backup_paths, 1):
            if verbose and total_paths > 10 and (idx % 10 == 0 or idx == 1 or idx == total_paths):
                print(f"  Scanning path {idx}/{total_paths}: {path_str}...")

            try:
                path = self._expand_path(path_str)

                if not path.exists():
                    continue

                if path.is_file():
                    if not self._is_excluded(path):
                        files_to_backup.append(path)
                elif path.is_dir():
                    for root, dirs, filenames in os.walk(path):
                        # Skip excluded directories
                        dirs[:] = [d for d in dirs if not self._is_excluded(Path(root) / d)]

                        for filename in filenames:
                            filepath = Path(root) / filename
                            if not self._is_excluded(filepath):
                                files_to_backup.append(filepath)
            except (OSError, PermissionError) as e:
                print(f"Warning: Cannot access {path_str}: {e}")

        return files_to_backup

    def _should_backup_file(self, filepath: Path) -> Tuple[bool, str]:
        """
        Determine if a file should be backed up.
        Returns: (should_backup, reason)
        """
        # Always backup user home directory files (not package-managed)
        if str(filepath).startswith(os.path.expanduser("~")):
            # Check if it's in a package, but still backup user configs
            if self.package_manager:
                package_info = self.package_manager.get_package_for_file(filepath)
                if package_info:
                    # User file owned by package - check if modified
                    is_modified = self.package_manager.is_file_modified_from_package(filepath)
                    if is_modified is True:
                        return (True, "user file modified from package")
                    elif is_modified is False:
                        return (False, "user file unchanged from package")
                    # Can't determine, be safe and backup
                    return (True, "user file (package status unknown)")
            return (True, "user configuration file")

        # For system files, check package ownership
        if self.package_manager:
            package_info = self.package_manager.get_package_for_file(filepath)

            if package_info:
                package_name, is_installed = package_info

                if not is_installed:
                    # Package not installed, don't backup
                    return (False, f"package {package_name} not installed")

                # Check if file is modified from package version
                is_modified = self.package_manager.is_file_modified_from_package(filepath)

                if is_modified is True:
                    return (True, f"modified from package {package_name}")
                elif is_modified is False:
                    return (False, f"unchanged from package {package_name}")
                else:
                    # Can't determine modification status
                    # Be conservative: if it's a config file, backup it
                    # Check if it's in a common config directory
                    config_dirs = ["/etc/", "/usr/local/etc/"]
                    if any(str(filepath).startswith(d) for d in config_dirs):
                        return (True, f"config file in package {package_name} (modification status unknown)")
                    return (False, f"package file {package_name} (not a config)")
            else:
                # Not owned by any package - likely user-created config
                return (True, "not owned by any package (user-created)")
        else:
            # Package checking disabled, backup all
            return (True, "package checking disabled")

    def _is_file_modified(self, filepath: Path) -> bool:
        """Check if file has been modified since last backup."""
        file_str = str(filepath)

        if file_str not in self.metadata["files"]:
            return True

        stored_hash = self.metadata["files"][file_str].get("hash", "")
        current_hash = self._calculate_hash(filepath)

        return stored_hash != current_hash

    def backup_file(self, filepath: Path) -> bool:
        """Backup a single file."""
        try:
            file_str = str(filepath)
            relative_path = filepath.relative_to(Path("/"))

            # Create backup directory structure
            backup_path = self.backup_dir / "files" / relative_path
            backup_path.parent.mkdir(parents=True, exist_ok=True)

            # Copy file
            shutil.copy2(filepath, backup_path)

            # Update metadata
            file_hash = self._calculate_hash(filepath)
            mtime = os.path.getmtime(filepath)

            self.metadata["files"][file_str] = {
                "hash": file_hash,
                "mtime": mtime,
                "backup_path": str(backup_path),
                "backed_up_at": datetime.now().isoformat()
            }

            return True
        except (OSError, PermissionError) as e:
            print(f"Error backing up {filepath}: {e}")
            return False

    def backup(self, force: bool = False, verbose: bool = True, dry_run: bool = False) -> Dict:
        """Perform backup of all modified configuration files."""
        if dry_run:
            print("🔍 DRY-RUN MODE: No files will be modified")
            print("-" * 80)

        if verbose:
            if self.package_manager:
                pm_type = self.package_manager.pm_type or "none"
                print(f"Package manager detected: {pm_type}")
            print("Scanning for configuration files...")

        files_to_backup = self._get_files_to_backup(verbose=verbose)

        if verbose:
            print(f"Found {len(files_to_backup)} file(s) to check...")
            print("Step 1: Checking package ownership and file status...")

        # Filter files based on package ownership and modification
        files_to_backup_filtered = []
        skipped_reasons = {}

        total_files = len(files_to_backup)
        for idx, filepath in enumerate(files_to_backup, 1):
            # Show progress every 50 files or at milestones
            if verbose and (idx % 50 == 0 or idx == 1 or idx == total_files):
                percentage = (idx / total_files) * 100
                print(f"  Checking file {idx}/{total_files} ({percentage:.1f}%): {filepath.name}...")

            should_backup, reason = self._should_backup_file(filepath)

            if should_backup:
                # Also check if file has been modified since last backup (unless force)
                if not force and not self._is_file_modified(filepath):
                    skipped_reasons[str(filepath)] = "unchanged since last backup"
                    continue
                files_to_backup_filtered.append((filepath, reason))
            else:
                skipped_reasons[str(filepath)] = reason

        if verbose:
            print(f"Step 1 complete: {len(files_to_backup_filtered)} files to backup, {len(skipped_reasons)} skipped")

        if not files_to_backup_filtered:
            if verbose:
                print("No files need to be backed up.")
                if skipped_reasons and verbose:
                    print(f"\nSkipped {len(skipped_reasons)} file(s):")
                    for filepath, reason in list(skipped_reasons.items())[:5]:
                        print(f"  - {filepath}: {reason}")
                    if len(skipped_reasons) > 5:
                        print(f"  ... and {len(skipped_reasons) - 5} more")
            return {"backed_up": 0, "skipped": len(skipped_reasons), "errors": 0}

        if verbose:
            print(f"\nStep 2: Backing up {len(files_to_backup_filtered)} file(s)...")

        backed_up = 0
        skipped = len(skipped_reasons)
        errors = 0
        total_to_backup = len(files_to_backup_filtered)

        for idx, (filepath, reason) in enumerate(files_to_backup_filtered, 1):
            # Show progress every 10 files or at milestones
            if verbose and (idx % 10 == 0 or idx == 1 or idx == total_to_backup):
                percentage = (idx / total_to_backup) * 100 if total_to_backup > 0 else 0
                print(f"  Backing up {idx}/{total_to_backup} ({percentage:.1f}%): {filepath}...")

            if dry_run:
                if verbose and idx <= 10:  # Only show first 10 in dry-run to avoid spam
                    print(f"[DRY-RUN] Would backup: {filepath} ({reason})")
                backed_up += 1
            else:
                if self.backup_file(filepath):
                    if verbose and idx <= 10:  # Only show first 10 to avoid spam
                        print(f"  ✓ Backed up: {filepath}")
                    backed_up += 1
                else:
                    if verbose:
                        print(f"  ✗ Error backing up: {filepath}")
                    errors += 1

        if verbose:
            print(f"Step 2 complete: {backed_up} files backed up, {errors} errors")

        if dry_run:
            print(f"\n[DRY-RUN] Would backup {backed_up} file(s), skip {skipped} file(s)")
            return {"backed_up": backed_up, "skipped": skipped, "errors": 0}

        # Save metadata
        if verbose:
            print("\nStep 3: Saving backup metadata...")
        self.metadata["backups"].append({
            "timestamp": datetime.now().isoformat(),
            "files_backed_up": backed_up,
            "total_files": len(files_to_backup)
        })
        self._save_metadata()
        if verbose:
            print("  ✓ Metadata saved")

        # Capture system info if enabled
        if self.backup_config.get("capture_system_info", True):
            if verbose:
                print("\nStep 4: Capturing system information...")
            self._capture_system_info()
            if verbose:
                print("  ✓ System info captured")

        # Initialize git repository if enabled
        if self.backup_config.get("use_git", True):
            if verbose:
                print("\nStep 5: Updating git repository...")
            self._init_git_repo()
            self._git_commit()
            if verbose:
                print("  ✓ Git repository updated")

        if verbose:
            print(f"\n{'='*80}")
            print(f"Backup complete: {backed_up} files backed up, {errors} errors, {skipped} skipped")
            print(f"{'='*80}")
        else:
            print(f"\nBackup complete: {backed_up} files backed up, {errors} errors")
        return {"backed_up": backed_up, "skipped": skipped, "errors": errors}

    def _init_git_repo(self):
        """Initialize git repository in backup directory."""
        git_dir = self.backup_dir / ".git"
        if not git_dir.exists():
            try:
                subprocess.run(["git", "init"], cwd=self.backup_dir,
                             capture_output=True, check=True)
                # Create .gitignore
                gitignore = self.backup_dir / ".gitignore"
                if not gitignore.exists():
                    gitignore.write_text("backup_metadata.json\n")
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass  # Git not available, continue without it

    def _git_commit(self):
        """Commit changes to git repository."""
        try:
            subprocess.run(["git", "add", "."], cwd=self.backup_dir,
                         capture_output=True, check=True)
            subprocess.run(["git", "commit", "-m",
                          f"Backup: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"],
                         cwd=self.backup_dir, capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass  # Git not available or no changes

    def _capture_system_info(self):
        """Capture system information for recovery context."""
        system_info = {
            "timestamp": datetime.now().isoformat(),
            "hostname": os.uname().nodename if hasattr(os, 'uname') else "unknown",
            "system": {},
            "packages": {}
        }

        # OS Information
        try:
            if Path("/etc/os-release").exists():
                with open("/etc/os-release", 'r') as f:
                    for line in f:
                        if '=' in line:
                            key, value = line.strip().split('=', 1)
                            system_info["system"][key] = value.strip('"')
        except Exception:
            pass

        # Kernel version
        try:
            if hasattr(os, 'uname'):
                system_info["system"]["kernel"] = os.uname().release
        except Exception:
            pass

        # Package manager info
        if self.package_manager and self.package_manager.pm_type:
            system_info["packages"]["manager"] = self.package_manager.pm_type

            # Get installed packages count
            try:
                if self.package_manager.pm_type == "dpkg":
                    result = subprocess.run(["dpkg-query", "-f", "${Package}\n", "-W"],
                                          capture_output=True, text=True)
                    if result.returncode == 0:
                        system_info["packages"]["installed_count"] = len(result.stdout.strip().split('\n'))
                elif self.package_manager.pm_type == "rpm":
                    result = subprocess.run(["rpm", "-qa"], capture_output=True, text=True)
                    if result.returncode == 0:
                        system_info["packages"]["installed_count"] = len(result.stdout.strip().split('\n'))
                elif self.package_manager.pm_type == "pacman":
                    result = subprocess.run(["pacman", "-Q"], capture_output=True, text=True)
                    if result.returncode == 0:
                        system_info["packages"]["installed_count"] = len(result.stdout.strip().split('\n'))
            except Exception:
                pass

        # Save system info
        system_info_file = self.backup_dir / "system_info.json"
        system_info_data = []

        if system_info_file.exists():
            try:
                with open(system_info_file, 'r') as f:
                    system_info_data = json.load(f)
            except Exception:
                system_info_data = []

        system_info_data.append(system_info)

        with open(system_info_file, 'w') as f:
            json.dump(system_info_data, f, indent=2)

    def verify(self) -> Dict:
        """Verify backup integrity."""
        print("Verifying backup integrity...")
        print("-" * 80)

        if not self.metadata["files"]:
            print("No files in backup to verify.")
            return {"verified": 0, "errors": 0, "missing": 0}

        verified = 0
        errors = 0
        missing = 0

        for file_str, backup_info in self.metadata["files"].items():
            backup_path = Path(backup_info.get("backup_path", ""))
            stored_hash = backup_info.get("hash", "")

            # Check if backup file exists
            if not backup_path.exists():
                print(f"❌ Missing: {backup_path}")
                missing += 1
                continue

            # Verify hash
            current_hash = self._calculate_hash(backup_path)
            if current_hash != stored_hash:
                print(f"❌ Hash mismatch: {file_str}")
                print(f"   Expected: {stored_hash[:16]}...")
                print(f"   Got:      {current_hash[:16]}...")
                errors += 1
            else:
                verified += 1

        print(f"\nVerification complete:")
        print(f"  ✓ Verified: {verified}")
        if errors > 0:
            print(f"  ❌ Errors: {errors}")
        if missing > 0:
            print(f"  ⚠ Missing: {missing}")

        return {"verified": verified, "errors": errors, "missing": missing}

    def diff(self, filepath: str = None, show_all: bool = False) -> bool:
        """Show differences between current and backed up files."""
        import difflib

        if show_all:
            files_to_diff = list(self.metadata["files"].keys())
        elif filepath:
            filepath = self._expand_path(filepath)
            file_str = str(filepath)
            if file_str not in self.metadata["files"]:
                print(f"Error: {filepath} not found in backup")
                return False
            files_to_diff = [file_str]
        else:
            print("Error: Specify --file or --all")
            return False

        if not files_to_diff:
            print("No files to compare.")
            return False

        for file_str in files_to_diff:
            backup_info = self.metadata["files"][file_str]
            backup_path = Path(backup_info["backup_path"])
            current_path = Path(file_str)

            if not backup_path.exists():
                print(f"❌ Backup file missing: {backup_path}")
                continue

            if not current_path.exists():
                print(f"📄 File not found on system: {file_str}")
                print(f"   (Would be restored from backup)")
                continue

            # Read files
            try:
                with open(backup_path, 'r', errors='ignore') as f:
                    backup_lines = f.readlines()
                with open(current_path, 'r', errors='ignore') as f:
                    current_lines = f.readlines()
            except Exception as e:
                print(f"⚠ Cannot compare {file_str}: {e}")
                continue

            # Compare
            if backup_lines == current_lines:
                print(f"✓ {file_str} - No differences")
            else:
                print(f"\n📝 Differences in {file_str}:")
                print("-" * 80)
                diff = difflib.unified_diff(
                    backup_lines,
                    current_lines,
                    fromfile=f"backup: {backup_path}",
                    tofile=f"current: {file_str}",
                    lineterm=''
                )
                for line in diff:
                    print(line)
                print("-" * 80)

        return True

    def history(self):
        """Show backup history."""
        if not self.metadata.get("backups"):
            print("No backup history available.")
            return

        print(f"Backup History ({len(self.metadata['backups'])} entries):")
        print("-" * 80)

        for i, backup in enumerate(reversed(self.metadata["backups"]), 1):
            timestamp = backup.get("timestamp", "Unknown")
            files_count = backup.get("files_backed_up", 0)
            total_files = backup.get("total_files", 0)

            try:
                dt = datetime.fromisoformat(timestamp)
                formatted_time = dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                formatted_time = timestamp

            print(f"{i}. {formatted_time}")
            print(f"   Files backed up: {files_count} / {total_files}")
            print()

    def export_backup(self, output_path: str) -> bool:
        """Export backup to a compressed archive."""
        import tarfile

        output = Path(output_path)
        if output.suffix not in ['.tar.gz', '.tgz', '.tar']:
            output = output.with_suffix('.tar.gz')

        print(f"Exporting backup to {output}...")

        try:
            with tarfile.open(output, 'w:gz') as tar:
                # Add all backup files
                files_dir = self.backup_dir / "files"
                if files_dir.exists():
                    tar.add(files_dir, arcname="files")

                # Add metadata
                if self.metadata_file.exists():
                    tar.add(self.metadata_file, arcname="backup_metadata.json")

                # Add system info
                system_info_file = self.backup_dir / "system_info.json"
                if system_info_file.exists():
                    tar.add(system_info_file, arcname="system_info.json")

                # Add config file
                if self.config_file.exists():
                    tar.add(self.config_file, arcname="backup_config.json")

            size_mb = output.stat().st_size / (1024 * 1024)
            print(f"✓ Export complete: {output} ({size_mb:.2f} MB)")
            return True
        except Exception as e:
            print(f"Error exporting backup: {e}")
            return False

    def import_backup(self, input_path: str, merge: bool = False) -> bool:
        """Import backup from a compressed archive."""
        import tarfile

        input_file = Path(input_path)
        if not input_file.exists():
            print(f"Error: Backup file not found: {input_path}")
            return False

        print(f"Importing backup from {input_file}...")

        try:
            with tarfile.open(input_file, 'r:*') as tar:
                # Extract to temporary directory first
                import tempfile
                with tempfile.TemporaryDirectory() as tmpdir:
                    tar.extractall(tmpdir)

                    # Verify structure
                    tmp_path = Path(tmpdir)
                    if not (tmp_path / "backup_metadata.json").exists():
                        print("Error: Invalid backup archive (missing metadata)")
                        return False

                    # Import metadata
                    if merge:
                        # Merge with existing metadata
                        with open(tmp_path / "backup_metadata.json", 'r') as f:
                            imported_metadata = json.load(f)

                        # Merge files
                        for file_str, info in imported_metadata.get("files", {}).items():
                            if file_str not in self.metadata["files"]:
                                self.metadata["files"][file_str] = info

                        # Merge backups history
                        self.metadata["backups"].extend(imported_metadata.get("backups", []))
                    else:
                        # Replace metadata
                        with open(tmp_path / "backup_metadata.json", 'r') as f:
                            self.metadata = json.load(f)

                    # Copy files
                    files_dir = tmp_path / "files"
                    if files_dir.exists():
                        backup_files_dir = self.backup_dir / "files"
                        if backup_files_dir.exists():
                            shutil.rmtree(backup_files_dir)
                        shutil.copytree(files_dir, backup_files_dir)

                    # Copy system info
                    system_info_src = tmp_path / "system_info.json"
                    if system_info_src.exists():
                        shutil.copy2(system_info_src, self.backup_dir / "system_info.json")

            self._save_metadata()
            print("✓ Import complete")
            return True
        except Exception as e:
            print(f"Error importing backup: {e}")
            return False

    def restore(self, filepath: str = None, restore_all: bool = False, dry_run: bool = False) -> bool:
        """Restore backed up files."""
        if dry_run:
            print("🔍 DRY-RUN MODE: No files will be modified")
            print("-" * 80)

        if restore_all:
            return self._restore_all(dry_run=dry_run)
        elif filepath:
            return self._restore_file(filepath, dry_run=dry_run)
        else:
            print("Error: Specify --file or --all")
            return False

    def _restore_file(self, filepath: str, dry_run: bool = False) -> bool:
        """Restore a single file."""
        filepath = self._expand_path(filepath)
        file_str = str(filepath)

        if file_str not in self.metadata["files"]:
            print(f"Error: {filepath} not found in backup")
            return False

        backup_info = self.metadata["files"][file_str]
        backup_path = Path(backup_info["backup_path"])

        if not backup_path.exists():
            print(f"Error: Backup file not found: {backup_path}")
            return False

        if dry_run:
            print(f"[DRY-RUN] Would restore: {filepath}")
            if filepath.exists():
                print(f"  (Existing file would be backed up first)")
            return True

        try:
            # Create parent directory if needed
            filepath.parent.mkdir(parents=True, exist_ok=True)

            # Backup existing file if it exists
            if filepath.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_existing = filepath.with_suffix(f".backup.{timestamp}")
                shutil.copy2(filepath, backup_existing)
                print(f"Existing file backed up to: {backup_existing}")

            # Restore file
            shutil.copy2(backup_path, filepath)
            print(f"✓ Restored: {filepath}")
            return True
        except (OSError, PermissionError) as e:
            print(f"Error restoring {filepath}: {e}")
            return False

    def _restore_all(self, dry_run: bool = False) -> bool:
        """Restore all backed up files."""
        if not self.metadata["files"]:
            print("No files to restore")
            return False

        if dry_run:
            print(f"[DRY-RUN] Would restore {len(self.metadata['files'])} file(s)...")
        else:
            print(f"Restoring {len(self.metadata['files'])} file(s)...")

        restored = 0
        errors = 0

        for file_str, backup_info in self.metadata["files"].items():
            if self._restore_file(file_str, dry_run=dry_run):
                restored += 1
            else:
                errors += 1

        if dry_run:
            print(f"\n[DRY-RUN] Would restore {restored} file(s)")
        else:
            print(f"\nRestore complete: {restored} files restored, {errors} errors")
        return errors == 0

    def list_backups(self):
        """List all backed up files."""
        if not self.metadata["files"]:
            print("No files backed up yet.")
            return

        print(f"\nBacked up files ({len(self.metadata['files'])}):")
        print("-" * 80)
        for file_str, info in sorted(self.metadata["files"].items()):
            backed_up_at = info.get("backup_path", "N/A")
            print(f"  {file_str}")
            print(f"    Backed up: {info.get('backed_up_at', 'Unknown')}")
            print(f"    Location: {backed_up_at}")
            print()

    def status(self):
        """Show backup status."""
        if self.package_manager:
            pm_type = self.package_manager.pm_type or "none"
            print(f"Package manager: {pm_type}")

        print("Scanning for configuration files...")
        files_to_backup = self._get_files_to_backup(verbose=True)
        print(f"Found {len(files_to_backup)} file(s)")

        # Filter by package ownership
        print("Checking package ownership and file status...")
        files_to_backup_filtered = []
        skipped_count = 0
        total_files = len(files_to_backup)

        for idx, filepath in enumerate(files_to_backup, 1):
            if idx % 50 == 0 or idx == 1 or idx == total_files:
                percentage = (idx / total_files) * 100
                print(f"  Checking {idx}/{total_files} ({percentage:.1f}%)...")

            should_backup, reason = self._should_backup_file(filepath)
            if should_backup:
                files_to_backup_filtered.append((filepath, reason))
            else:
                skipped_count += 1

        print("Checking for modified files...")
        modified = [f for f, r in files_to_backup_filtered if self._is_file_modified(f)]

        print(f"Total files scanned: {len(files_to_backup)}")
        print(f"Files to backup (installed & modified): {len(files_to_backup_filtered)}")
        print(f"Files skipped (not installed/unchanged): {skipped_count}")
        print(f"Modified files needing backup: {len(modified)}")
        print(f"Backed up files: {len(self.metadata['files'])}")
        print(f"Backup location: {self.backup_dir}")

        if modified:
            print(f"\nModified files needing backup:")
            for f, reason in modified[:10]:  # Show first 10
                print(f"  - {f} ({reason})")
            if len(modified) > 10:
                print(f"  ... and {len(modified) - 10} more")

    def auto_detect_configs(self, update_config: bool = False, verbose: bool = True) -> List[str]:
        """
        Automatically detect configuration files and directories.
        Returns list of paths that should be backed up.
        """
        if verbose:
            print("Auto-detecting configuration files...")
            print("=" * 80)

        detected_paths = set()

        # 1. Scan common config directories
        if verbose:
            print("\nStep 1: Scanning common configuration directories...")
        common_dirs = [
            "/etc/",
            os.path.expanduser("~/.config/"),
            os.path.expanduser("~/.local/share/"),
            os.path.expanduser("~/"),
        ]

        config_extensions = {'.conf', '.config', '.cfg', '.ini', '.yaml', '.yml', '.json', '.toml', '.xml'}
        config_names = {'config', 'rc', 'profile', 'bashrc', 'zshrc', 'vimrc', 'gitconfig'}

        for base_dir in common_dirs:
            base_path = Path(base_dir)
            if not base_path.exists():
                continue

            if verbose:
                print(f"  Scanning {base_dir}...")

            try:
                # Limit depth to avoid scanning too deep
                for root, dirs, files in os.walk(base_path):
                    # Skip certain directories
                    dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', '.git']]

                    # Check depth (max 3 levels deep for /etc, unlimited for home)
                    depth = root[len(str(base_path)):].count(os.sep)
                    if base_dir == "/etc/" and depth > 3:
                        dirs.clear()
                        continue

                    for file in files:
                        filepath = Path(root) / file
                        # Check if it looks like a config file
                        if (filepath.suffix.lower() in config_extensions or
                            any(name in file.lower() for name in config_names) or
                            file.startswith('.')):
                            # Add parent directory or file itself
                            if filepath.is_file():
                                # For /etc, add the directory; for home, add specific files
                                if str(filepath).startswith('/etc/'):
                                    # Add directory containing the config
                                    parent_dir = filepath.parent
                                    if parent_dir != Path('/etc'):
                                        detected_paths.add(str(parent_dir))
                                else:
                                    # For home directory, add the file or its parent
                                    detected_paths.add(str(filepath))
            except (OSError, PermissionError) as e:
                if verbose:
                    print(f"    Warning: Cannot scan {base_dir}: {e}")

        if verbose:
            print(f"  Found {len(detected_paths)} paths from directory scanning")

        # 2. Get conffiles from package manager
        if self.package_manager and self.package_manager.pm_type:
            if verbose:
                print(f"\nStep 2: Finding configurable files from package manager ({self.package_manager.pm_type})...")

            try:
                if self.package_manager.pm_type == "dpkg":
                    # Get all conffiles from dpkg
                    result = subprocess.run(
                        ["dpkg-query", "-W", "-f=${Conffiles}\n"],
                        capture_output=True,
                        text=True,
                        check=False
                    )
                    if result.returncode == 0:
                        for line in result.stdout.strip().split('\n'):
                            if line.strip():
                                parts = line.split()
                                if parts:
                                    conf_path = parts[0]
                                    if conf_path.startswith('/etc/'):
                                        # Add parent directory
                                        parent = str(Path(conf_path).parent)
                                        if parent != '/etc':
                                            detected_paths.add(parent)

                elif self.package_manager.pm_type == "pacman":
                    # For pacman, we can't easily get all conffiles, but we can scan /etc
                    # This is already covered in step 1
                    pass

                # For other package managers, directory scanning should cover it
            except Exception as e:
                if verbose:
                    print(f"    Warning: Could not query package manager: {e}")

        # 3. Add important system config files
        if verbose:
            print("\nStep 3: Adding important system configuration files...")
        important_files = [
            "/etc/fstab",
            "/etc/hosts",
            "/etc/hostname",
            "/etc/default/grub",
            os.path.expanduser("~/.bashrc"),
            os.path.expanduser("~/.zshrc"),
            os.path.expanduser("~/.profile"),
            os.path.expanduser("~/.ssh/config"),
        ]

        for file_path in important_files:
            if Path(file_path).exists():
                detected_paths.add(file_path)

        # Convert to sorted list
        detected_paths_list = sorted(detected_paths)

        if verbose:
            print(f"\nAuto-detection complete!")
            print(f"Found {len(detected_paths_list)} configuration paths")
            print("\nDetected paths:")
            for path in detected_paths_list[:20]:  # Show first 20
                print(f"  - {path}")
            if len(detected_paths_list) > 20:
                print(f"  ... and {len(detected_paths_list) - 20} more")

        # Update config file if requested
        if update_config:
            if verbose:
                print(f"\nUpdating backup_config.json...")

            # Merge with existing config (don't overwrite, just add new ones)
            existing_paths = set(self.backup_config.get("backup_paths", []))
            new_paths = detected_paths_list
            all_paths = sorted(existing_paths | set(new_paths))

            self.backup_config["backup_paths"] = all_paths

            # Save updated config
            try:
                with open(self.config_file, 'w') as f:
                    json.dump(self.backup_config, f, indent=2)
                if verbose:
                    print(f"✓ Updated backup_config.json with {len(all_paths)} total paths")
                    print(f"  (Added {len(new_paths) - len(existing_paths & set(new_paths))} new paths)")
            except Exception as e:
                print(f"Error updating config file: {e}")

        return detected_paths_list


def main():
    parser = argparse.ArgumentParser(
        description="Linux Configuration Backup Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s backup                    # Backup all modified files
  %(prog)s backup --force             # Backup all files (even unchanged)
  %(prog)s backup --dry-run            # Preview what would be backed up
  %(prog)s restore --all              # Restore all backed up files
  %(prog)s restore --file /etc/bluetooth/main.conf  # Restore specific file
  %(prog)s restore --all --dry-run    # Preview restore
  %(prog)s list                       # List all backed up files
  %(prog)s status                     # Show backup status
  %(prog)s verify                      # Verify backup integrity
  %(prog)s diff --file /etc/bluetooth/main.conf  # Show differences
  %(prog)s diff --all                 # Show all differences
  %(prog)s history                    # Show backup history
  %(prog)s export backup.tar.gz       # Export backup archive
  %(prog)s import backup.tar.gz      # Import backup archive
  %(prog)s auto-detect                # Auto-detect config files
  %(prog)s auto-detect --update-config  # Auto-detect and update config file
        """
    )

    parser.add_argument("command", choices=[
        "backup", "restore", "list", "status", "verify",
        "diff", "history", "export", "import", "auto-detect"
    ], help="Command to execute")

    # Common arguments
    parser.add_argument("--file", help="File path (for restore/diff commands)")
    parser.add_argument("--all", action="store_true",
                       help="Apply to all files (for restore/diff commands)")
    parser.add_argument("--force", action="store_true",
                       help="Force backup even if file hasn't changed")
    parser.add_argument("--backup-dir", default=None,
                       help="Backup directory (default: ~/.config_backup)")
    parser.add_argument("--no-package-check", action="store_true",
                       help="Disable package ownership checking (backup all files)")
    parser.add_argument("--dry-run", action="store_true",
                       help="Preview changes without modifying files")

    # Export/Import arguments
    parser.add_argument("--output", "-o", help="Output file (for export command)")
    parser.add_argument("--input", "-i", help="Input file (for import command)")
    parser.add_argument("--merge", action="store_true",
                       help="Merge with existing backup (for import command)")
    parser.add_argument("--update-config", action="store_true",
                       help="Update backup_config.json with detected paths (for auto-detect command)")

    args = parser.parse_args()

    # Determine if we should be verbose (for status/backup commands)
    verbose = args.command in ["backup", "status", "auto-detect"]

    backup_tool = ConfigBackup(backup_dir=args.backup_dir,
                              check_packages=not args.no_package_check,
                              verbose=verbose)

    if args.command == "backup":
        backup_tool.backup(force=args.force, dry_run=args.dry_run)
    elif args.command == "restore":
        backup_tool.restore(filepath=args.file, restore_all=args.all, dry_run=args.dry_run)
    elif args.command == "list":
        backup_tool.list_backups()
    elif args.command == "status":
        backup_tool.status()
    elif args.command == "verify":
        backup_tool.verify()
    elif args.command == "diff":
        backup_tool.diff(filepath=args.file, show_all=args.all)
    elif args.command == "history":
        backup_tool.history()
    elif args.command == "export":
        if not args.output:
            print("Error: --output required for export command")
            parser.print_help()
            return
        backup_tool.export_backup(args.output)
    elif args.command == "import":
        if not args.input:
            print("Error: --input required for import command")
            parser.print_help()
            return
        backup_tool.import_backup(args.input, merge=args.merge)
    elif args.command == "auto-detect":
        backup_tool.auto_detect_configs(update_config=args.update_config)


if __name__ == "__main__":
    main()

