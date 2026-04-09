# Tools

> [!WARNING]  
> Disclaimer: these are one-off tools for debugging and testing of functionality.
> These are not to be used in production and can lead to data corruption.

## check.py

A tool to find and manipulate encrypted data stored in the backend database.

## create_conf.py

Very simple script to produce a config file from the j2 template and a json file containing the variables.

## create_csv.py

Export data in RIVM DPV161 or DPV210 format.
Note this script is actually production ready.

## create_hsm_key.py

Create a private key in a HSM slot with an optional label.

## create_testdata.py

Create randomized vaccination test data.

## decode.py

Decode double encrypted data using HSM and EC private key.

## delete_hsm_key.py

Delete a private key from the HSM.

## encrypt_pincode.py

Encrypt HSM pincode.

## encrypt_table.py

Encrypt BSN and BIG, this was to be used in a future version of ZKVI that never materialized.

## generate_key.py

Simple script to generate EC keypairs.

## getdossier.py

Script to retrieve ZKVI dossier data for debugging purposes.

## get_hsm_key_label.py

Get HSM key label hash for any given input.

## github_create_softhsm.sh

Create a SoftHSM (used in GitHub actions for automated testing).

## hash_exported_vaccinations.py

Calculate the sha-256 for all previously exported vaccinations that don't have this value yet.

Returns a list of vaccination objects: vaccination_id, sh256, line_number.

## hsm.py

Decrypt a given text file using the HSM.

## read_hsm_dbkey.py

Retrieve and decrypt an EC private key from HSM.

## redo.py

Tool used to update encrypted blob data based on new configuration.

## renamekey.py

Rename a key in the HSM.

## setup-hsm.sh

Fresh setup of HSM, this should never be ran in production!

## show_pincode.py

Decrypt encrypted pincode.

## zkvi_deduplication.py

Tool to deduplicate ZKVI dossiers that have been mis-entered.

## zkvi_export.py

Export ZKVI data to RIVM in DPV210 or DPV161 format.

## zkvi_pdfs.py

Generate ZKVI final export PDFs and associated HL7 FHIRE documents in JSON and XML format.

