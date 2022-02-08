#!/usr/bin/env bash
# Run with AANSLUITCODE=<rivm aansluitnummer> $PWD/run_rivm_upload_dpv210.sh
set -euo pipefail

/usr/bin/logger "Starting RIVM DPV210 export"

CODE_DIR=/usr/local/harrie5/current
CSV_DIR=/usr/local/harrie5/csv_files

VOLGNUMMER=$(cat ${CSV_DIR}/volgnummer.dpv210)

cd ${CODE_DIR}
source .venv/bin/activate

# Created files only have to be readable by the owner.
umask 077

AANSLUITCODE="${AANSLUITCODE:-AD_B0001}"

FILENAME=${CSV_DIR}/${AANSLUITCODE}_$(date +%Y%m%d%H%M)_$(printf "%03d" ${VOLGNUMMER}).csv.smime

# Generate the export file.
python -m tools.create_csv --dpv210 --encrypt --output ${FILENAME}

if [ -f ${FILENAME} ]; then
  ./sftp_rivm_csv_upload_file.sh ${FILENAME}
  if [ $? != 0 ]; then
    /usr/bin/logger "ERROR: RIVM DPV210 upload failed for ${FILENAME} (DPV210)"
  else
    /usr/bin/logger "RIVM DPV210 export successful ${FILENAME} uploaded (DPV210)"
  fi
else
  /usr/bin/logger "ERROR: RIVM DPV210 export failed for ${FILENAME} (DPV210)"
fi

echo $((VOLGNUMMER+1)) > ${CSV_DIR}/volgnummer.dpv210

