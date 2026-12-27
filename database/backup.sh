#!/bin/bash
# Encrypted daily backup. Put the sfbs_backup login in ~/.my.cnf (chmod 600).
# Restore: gpg -d FILE.gpg | gunzip | mysql -u root -p sports_facility_booking
set -euo pipefail
umask 077
mkdir -p "$HOME/backups"
mysqldump --single-transaction sports_facility_booking | gzip |
  gpg --symmetric --cipher-algo AES256 --batch --pinentry-mode loopback \
      --passphrase-file "$HOME/.backup_pass" -o "$HOME/backups/sfbs_$(date +%F_%H%M).sql.gz.gpg"
