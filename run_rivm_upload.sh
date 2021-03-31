#!/usr/bin/env bash

set -euo pipefail

/usr/bin/logger "Starting RIVM export"

CODE_DIR=/usr/local/harrie5/current
CSV_DIR=/usr/local/harrie5/csv_files

cd $CODE_DIR
source .venv/bin/activate

# Created files only have to be readable by the owner.
umask 077

FILENAME=$CSV_DIR/BRBA-B0001-$(date +%Y%m%d%H%M).csv.smime

# Generate the export file.
python -m tools.create_csv -e -o $FILENAME

if [ -f $FILENAME ]; then
#  mv $FILE $CSV_DIR

  ./sftp_rivm_csv_upload_file.sh $FILENAME
  if [ $? != 0 ]; then
    /usr/bin/logger "ERROR: RIVM upload failed for $FILENAME"
  else
    /usr/bin/logger "RIVM export successful $FILENAME uploaded"
#    rm $FILENAME
  fi
else
  /usr/bin/logger "ERROR: RIVM export failed for $FILENAME"
fi
