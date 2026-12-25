#!/usr/bin/env bash
# Read-only check: did a BIOS put a copy of the backup partition table in the wrong place?
#
#   sudo bash check_disks.sh /dev/sda /dev/sdb ...
#
# Name whole disks, not partitions. Run it on the system that sees the disks (inside the VM, if they
# are passed through). It reads one sector per disk and writes nothing. "No copy" does not prove that
# nothing happened: the place may have been written again since. A regular file is accepted as well,
# for tests. Exit code: 0 done, read the lines; 1 a disk could not be read; 2 wrong usage.
set -u -o pipefail
LIMIT=4294967296 # 2^32 sectors of 512 bytes = 2 TiB
if [ $# = 0 ]; then echo "usage: sudo bash check_disks.sh /dev/sda /dev/sdb ..." >&2; exit 2; fi
unread=0
not_read() { echo "$1: $2, NOT CHECKED"; unread=1; }
for disk in "$@"; do
  [ -e "$disk" ] || { not_read "$disk" "not found"; continue; }
  [ -r "$disk" ] || { not_read "$disk" "no permission to read it, run this as root"; continue; }
  if [ -b "$disk" ]; then
    size=$(blockdev --getss "$disk") && sectors=$(blockdev --getsz "$disk") || { not_read "$disk" "its size cannot be read"; continue; }
    [ "$size" = 512 ] || { echo "$disk: sectors are not 512 bytes, not checked"; continue; }
  elif [ -f "$disk" ]; then sectors=$(($(stat -c %s "$disk") / 512))
  else not_read "$disk" "not a disk"; continue; fi
  if [ "$sectors" -le "$LIMIT" ]; then echo "$disk: 2 TiB or smaller, cannot be affected"; continue; fi
  # The backup table is the last 33 sectors of a disk. The very last one begins with "EFI PART".
  right=$((sectors - 33)) wrong=$(((sectors - 33) % LIMIT))
  if [ "$right" = "$wrong" ]; then echo "$disk: only just over 2 TiB, not checked"; continue; fi
  mark=$(dd if="$disk" bs=512 skip=$((wrong + 32)) count=1 status=none | head -c 8 | tr -d '\0') || { not_read "$disk" "read error"; continue; }
  if [ "$mark" = "EFI PART" ]; then
    echo "$disk: AFFECTED, a copy of the backup partition table is at sectors $wrong to $((wrong + 32))"
  else echo "$disk: no copy found at sectors $wrong to $((wrong + 32))"; fi
done
exit "$unread"
