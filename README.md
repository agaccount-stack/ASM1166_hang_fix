# ASM1166 hang fix

Modified firmware for SATA cards with the chip ASMedia ASM1166. It is for PCs that hang at power-on when six SSDs are connected to such a card.

**Please use the new version from December 2026.** With it the card really runs our firmware, the SSDs get enough time to start, and the power saving of
the card works. The version from April 2026 does not harm your card, but it helped only by accident:
[here is why](#why-the-first-version-did-not-work-as-intended).

## What it does

With six Intel S4500 SSDs on one card, our PC hung at power-on and the BIOS did not load. With six hard disks there was no problem.

With this firmware the PC starts and finds all six SSDs.

If your card works well, you do not need it.

## Why it is needed

These SSDs need a few seconds after power-on until they are ready. The original firmware of the card does not wait that long. With six SSDs
connected, it sends the first command after less than a second. We think that one of the SSDs then does not answer. The card waits for it, and the PC
hangs.

A normal firmware update did not help. All versions that we know have the same short pause.

## How it works

The original firmware already has a short pause before the first command. We made this pause longer: about 6 seconds instead of less than one. So the
SSDs have time to get ready.

The [recommended file](#which-file-do-i-need) also tells the PC that the card has six ports. This is the real number, but the original says 30. Linux
looks at every port, so it now starts a few seconds faster.

Everything else is ASMedia's original firmware. We believe that the longer pause is what helps, but we have not proven it.

## Why the first version did not work as intended

With the files from April, six SSDs were found, and we thought that our change had done it. **But it was an accident:**

1. We had changed the firmware, but one checksum in the file was wrong.
2. ASMedia's flash tool did not notice this and wrote the file to the card.
3. The chip is stricter. As far as we can tell, it ignored our firmware and started an old one that is built into the chip.
4. This built-in firmware happens to get along better with six SSDs. So it looked as if our change had worked.

So our change never ran. It would not have helped anyway, because it was in a part of the firmware that the card does not use at power-on. Our
explanation from April, a "FIS storm", was wrong too.

The built-in firmware also has a disadvantage: the power saving of the card does not work with it, and the PC needs more power when idle.

**Now it works as intended:** the checksums are right, the card really runs our firmware, and the pause is in the right place. The power saving works too.

## If you use one of the old files

Your card is fine, the old files do not harm it. But we recommend the new version, because it works as intended and the power saving of the card works too.

The old files have `patch` in their names. With one of them the card shows the version `190606-FFF0-00`.

**Is it the old SilverStone file, and do you have disks or SSDs larger than 2 TB?** The original firmware from SilverStone (211108) has a bug that can
destroy data on them. We did not add this bug: our file is SilverStone's firmware, with one small change in another place. So the bug is in both. Read
[what to do](firmware/max-2tb-disks/README.md).

## Which file do I need?

**For a card with six SATA connectors, take the first one.** The word after `ASM1166` in a name says where the original comes from, not which card the
file is for. `start6s` means that the card waits about 6 seconds.

In [`firmware/`](firmware):

| File | What it is |
|---|---|
| `ASM1166_winraid_221118-0000_6ports_start6s.ROM` | **Recommended.** Made from ASMedia's version 221118, which users share in the [Win-Raid forum](https://winraid.level1techs.com/t/latest-firmware-for-asm1064-1166-sata-controllers/98543/2) |
| `ASM1166_winraid_221118-0000_start6s.ROM` | The same, but it shows 30 ports like the original. For cards with more than six connectors, or with a port multiplier behind the card |
| `ASM1166_radxa_241025-05_start6s.ROM` | Made from the firmware of [Radxa](https://dl.radxa.com/accessories/m2-to-hexa-sata-adapter/tools/) for its M.2 to Hexa SATA adapter |
| `ASM1166_station-drivers_241224_start6s.ROM` | Made from ASMedia's version 241224, from the website [Station-Drivers](https://www.station-drivers.com/) |
| `ASM1166_topton_250613_start6s.ROM` | Made from version 250613, the newest that we know. It comes from a seller of Topton mainboards. A buyer published it on GitHub as `ASM1166-firmware-250613-0000-00` |

The last three need a flash chip with at least 256 KiB, and we have not tried them on a real card. Newer is not better here: the part that we changed
is the same in all of them.

In [`firmware/max-2tb-disks/`](firmware/max-2tb-disks), **only for disks and SSDs up to 2 TB**:

| File | What it is |
|---|---|
| `ASM1166_silverstone_211108_6ports_start6s_MAX-2TB-DISKS.ROM` | Made from the firmware of [SilverStone](https://www.silverstonetek.com/en/product/info/expansion-cards/ECS06/) for its card ECS06. Shows six ports |
| `ASM1166_silverstone_211108_start6s_MAX-2TB-DISKS.ROM` | The same, but it shows 30 ports |
| `ASM1166_winraid_201105_start6s_MAX-2TB-DISKS.ROM` | Made from ASMedia's version 201105, from the [Win-Raid forum](https://winraid.level1techs.com/t/latest-firmware-for-asm1064-1166-sata-controllers/98543/67). Not tried on a real card |

> [!CAUTION]
> **Do not use these three files with disks or SSDs larger than 2 TB.** The original firmware from SilverStone (211108) and ASMedia's version 201105 have
> a bug that can destroy data on them. We did not add this bug. Our files are this original firmware with small changes in other places, so
> the bug is still in them. The files in the first table are made from newer versions without this bug.
> [More about it](firmware/max-2tb-disks/README.md)

## Before you flash

- **You do this at your own risk.** A card can become unusable, and then only a hardware programmer helps.
- **Only for the ASM1166.** If the chip is on a mainboard or in a NAS, ask its maker for a firmware first.
- **Have a backup of your data.**
- **We tried it with one PCIe card, one PC and six Intel S4500 SSDs, and only read from them.** We do not know how it works with other cards or drives.
- The card needs about 5 seconds longer at every start. If a drive is missing, restart the PC once.

## How to flash

You need Linux and our tool [asm1166-flasher](https://github.com/agaccount-stack/asm1166-flasher). Its README explains every step. In short:

1. Switch the PC off and unplug the drives from the card. Start a live Linux from a USB stick.
2. Write the file:

   ```
   sudo ./asm1166-flasher flash ASM1166_winraid_221118-0000_6ports_start6s.ROM
   ```

   The tool first saves the old firmware to a file. Copy this backup to another device now: a live Linux loses all files when the PC is switched off.
3. Switch the PC off completely and start the live Linux again. Unpack the tool again and look at the card:

   ```
   sudo ./asm1166-flasher list
   ```

   It must show the version of the file, here `221118-0000-00`. If it shows `190606-FFF0-00`, the chip did not accept the file.
4. Switch the PC off and connect all drives again. Only then start your normal system, or a RAID or a pool may start without them.

Back to the old firmware: `sudo ./asm1166-flasher restore YOUR-BACKUP.rom`

Please do not use ASMedia's own flash tools. They do not notice a mistake like ours in April, and the one for Linux cannot make a backup. Our tool
checks the file first and always makes a backup.

## Check the files yourself

`SHA256SUMS` contains the checksums of all firmware files. `python3 build_images.py ORIGINALS` builds them again from ASMedia's originals in the folder
ORIGINALS and shows every byte that we changed. The tables above say where the originals come from.

## Licence

Scripts and texts: MIT, see [LICENSE](LICENSE). The `.ROM` files contain firmware of ASMedia Technology Inc. and are not covered by it. This project has no
connection with ASMedia, SilverStone, Radxa, Topton or Intel.
