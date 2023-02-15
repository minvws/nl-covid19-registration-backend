# HSM magic

Dit is een stukje documentatie en dient niet 1 op 1 gebruikt te worden als copy-paste oplossing.

Aannames:

## list slots

    pkcs11-tool --module /usr/local/lib/utimaco/libcs_pkcs11_R2.so -L

* Token label is momenteel van Testomgeving Slot 4 ..  dient aangepast
* secrets/hsm-key-slot4.pin is een niet-encrypted pin / password voor de HSM
    * Dit is momenteel niet meer het geval op onze omgevingen

## check pin

  `wc secrets/hsm-key-slot4.pin`

  verwachte output: 0 1 12

## List objects

    p11tool --login --set-pin=`cat secrets/hsm-key-slot4.pin` "pkcs11:token=T-HSM-BRBA-slot4" --info 

## no objects found ofzo

    p11tool --generate-rsa --bits 4096 --label changeme "pkcs11:token=T-HSM-BRBA-slot4" --login --set-pin=`cat secrets/hsm-key-slot4.pin` --outfile "ontvanger.pub"

## ontvanger.pub heeft een pubkey, maar er een cert bij.

    openssl req -new -x509 -nodes -subj /CN=testCertificate -engine pkcs11 -keyform engine -key "pkcs11:token=T-HSM-BRBA-slot4;object=changeme;pin-value=`cat secrets/hsm-key-slot4.pin`" > ontvanger.pem 


## Toon het serial uit het certificaat

    openssl x509 -noout -serial -in ontvanger.pem

## Key label aanpassen

TODO: Wat is de motivatie om het aan te willen passen? Gaat van iets voorspelbaars 'changeme' naar iets wat weinig zegt.

    . .venv/bin/activate 

    HSM_SLOT_LABEL='T-HSM-BRBA-slot4' USERPIN=`cat secrets/hsm-key-slot4.pin` PKCS_MODULE=/usr/local/lib/utimaco/libcs_pkcs11_R2.so python3 tools/renamekey.py changeme 2936B7E69D4B326B65113C711510D75C95AF6A68

Output lijkt hier dubbel, eerste is voor de private key, daarna voor de public key

## Found (old) key changeme
## Copying old to 2936B7E69D4B326B65113C711510D75C95AF6A68
## Found (new) key 2936B7E69D4B326B65113C711510D75C95AF6A68
## Destroying (old) key changeme
## Found (old) key changeme
## Copying old to 2936B7E69D4B326B65113C711510D75C95AF6A68
## Found (new) key 2936B7E69D4B326B65113C711510D75C95AF6A68
## Destroying (old) key changeme

    p11tool --login --set-pin=`cat secrets/hsm-key-slot4.pin` "pkcs11:token=T-HSM-BRBA-slot4" --info

## Toont twee objects met dat label

