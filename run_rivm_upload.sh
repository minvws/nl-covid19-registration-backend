#!/usr/bin/env bash

/usr/bin/logger "Starting RIVM export"

CODE_DIR=/usr/local/harrie5/current
CSV_DIR=/usr/local/harrie5/csv_files

cd $CODE_DIR
source .venv/bin/activate

# Generate the export file.
FILE=$(python -m tools.create_csv -e)

if [ -f $FILE ]; then
  mv $FILE $CSV_DIR

  ./sftp_rivm_csv_upload_file.sh $CSV_DIR/$FILE
  if [ $? != 0 ]; then
    /usr/bin/logger "ERROR: RIVM upload failed for $FILE"
  else
    /usr/bin/logger "RIVM export successful $FILE uploaded"
    rm $CSV_DIR/$FILE
  fi
else
  /usr/bin/logger "ERROR: RIVM export failed for $FILE"
fi
