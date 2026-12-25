# Only for disks and SSDs up to 2 TB

**Never connect a disk or SSD larger than 2 TB to a card with one of the three files in this folder.** They can destroy data on it, at every start of the
PC and without a message. Disks and SSDs up to 2 TB cannot be hit.

**This is a bug in the original firmware. We did not add it.** The firmware comes from ASMedia, and SilverStone offers it as version 211108 for its card
ECS06. Our files are this original firmware with small changes in other places. We changed nothing in the part with the bug. So it is in both: in
SilverStone's own firmware and in our files. The same is true for ASMedia's version 201105.

**The way out:** [`ASM1166_winraid_221118-0000_6ports_start6s.ROM`](../ASM1166_winraid_221118-0000_6ports_start6s.ROM). It is made from a newer version
without this bug and fits the same flash chips. For a card with more than six SATA connectors, or with a port multiplier behind it, take
[`ASM1166_winraid_221118-0000_start6s.ROM`](../ASM1166_winraid_221118-0000_start6s.ROM).

## What happens

A firmware file also contains a driver for the PC's UEFI BIOS. In old versions from ASMedia this driver cuts off the upper part of large sector
numbers. A write to a place behind 2 TiB (about 2.2 TB) then lands in the first 2 TiB of the disk, in the middle of your files.

Some BIOSes write there at every start, to "repair" the copy of the partition table at the end of the disk. Linux has its own driver and is not affected,
but the damage is done before it starts.

## Which original firmware has the bug

| Version on the card or in the file | Bug |
|---|---|
| 191114, 201105, 211108 (SilverStone) | **yes**. Owners of cards with 211108 have lost data |
| 191017 | **yes**, according to reports |
| other versions older than 221118 | unknown, treat them as affected |
| 240625 | no, according to two reports |
| 221118, 241025, 241224, 250613 | no |

`sudo ./asm1166-flasher list` shows the version on the card.

Our old file `ASM1166_silverstone_patch_v1_d20ms.ROM` is SilverStone's 211108 with a small change, so it has the bug too. A card with it
shows `190606-FFF0-00`: the chip does not run its firmware, but the PC can still run the driver in it.

## If a larger disk or SSD was connected to such a card

1. Switch the PC off and disconnect the disk from the card.
2. Do not start your normal system while disks of a RAID or a pool are missing. Start a live Linux from a USB stick and
   [flash](../../README.md#how-to-flash) a file without the bug there.
3. Check the disk with [`check_disks.sh`](../../check_disks.sh), best at another SATA controller. The script only reads:

   ```
   sudo bash check_disks.sh /dev/sdX
   ```

   - `AFFECTED`: a copy of the partition table is in the wrong place, and the sectors in this line were overwritten. Do not repair the partition table. First find out which
     files use these sectors, and restore them from a backup. On ZFS a scrub finds the damage.
   - `no copy found` does **not** prove that nothing happened. The place may have been written again since then.

If the card is passed to a virtual machine, its BIOS can run the driver as well. Hide the option ROM from it, in QEMU and Proxmox with `rombar=0`.
