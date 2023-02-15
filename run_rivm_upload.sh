#!/usr/bin/env bash
# Run with AANSLUITCODE=<rivm aansluitnummer> $PWD/run_rivm_upload.sh

set -euo pipefail

/usr/bin/logger "Starting DPV_161 RIVM export"

CODE_DIR=/usr/local/harrie5/current
CSV_DIR=/usr/local/harrie5/csv_files

cd ${CODE_DIR}
source .venv/bin/activate

# Created files only have to be readable by the owner.
umask 077

AANSLUITCODE="${AANSLUITCODE:-BRBA-B0001}"

FILENAME=${CSV_DIR}/${AANSLUITCODE}-$(date +%Y%m%d%H%M).csv.smime

# Generate the export file.
if [[ "${AANSLUITCODE}" == "ZKVI-Z0001" ]]; then
  python -m tools.create_csv --encrypt --dossier --output ${FILENAME}
else
  python -m tools.create_csv --encrypt --output ${FILENAME}
fi

if [ -f ${FILENAME} ]; then
  ./sftp_rivm_csv_upload_file.sh ${FILENAME}
  if [ $? != 0 ]; then
    /usr/bin/logger "ERROR: RIVM upload failed for ${FILENAME}"
  else
    /usr/bin/logger "RIVM export successful ${FILENAME} uploaded"
  fi
else
  /usr/bin/logger "ERROR: RIVM export failed for ${FILENAME}"
fi

