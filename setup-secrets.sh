#!/bin/bash
echo $PWD
rm -rf secrets
rm -f ontvanger.pem
rm -f yubi.pem
mkdir -p secrets

echo '0000' > secrets/yubi.pin
echo '0000' > secrets/hsm.pin
docker run -it -v $PWD/secrets:/secrets --user "$(id -u):$(id -g)" --rm php -r '$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/ec.pub", base64_encode(sodium_crypto_box_publickey($keypair))); file_put_contents("/secrets/ec.priv", base64_encode(sodium_crypto_box_secretkey($keypair)));'
docker run -it -v $PWD/secrets:/secrets --user "$(id -u):$(id -g)" --rm php -r '$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/dossier_db_key.pub", base64_encode(sodium_crypto_box_publickey($keypair))); file_put_contents("/secrets/dossier_db_key.priv", base64_encode(sodium_crypto_box_secretkey($keypair)));'
docker run -it -v $PWD/secrets:/secrets --user "$(id -u):$(id -g)" --rm php -r '$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/audit_db_key.pub", base64_encode(sodium_crypto_box_publickey($keypair))); file_put_contents("/secrets/audit_db_key.priv", base64_encode(sodium_crypto_box_secretkey($keypair)));'
docker run -it -v $PWD/secrets:/secrets --user "$(id -u):$(id -g)" --rm php -r '$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/audit_events.pub", base64_encode(sodium_crypto_box_publickey($keypair))); file_put_contents("/secrets/audit_events.priv", base64_encode(sodium_crypto_box_secretkey($keypair)));'
docker run -it -v $PWD/secrets:/secrets --user "$(id -u):$(id -g)" --rm php -r '$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/inspections.pub", base64_encode(sodium_crypto_box_publickey($keypair))); file_put_contents("/secrets/inspections.priv", base64_encode(sodium_crypto_box_secretkey($keypair)));'
docker run -it -v $PWD/secrets:/secrets --user "$(id -u):$(id -g)" --rm php -r '$keypair = sodium_crypto_box_keypair(); file_put_contents("/secrets/redis_export_key.pub", base64_encode(sodium_crypto_box_publickey($keypair))); file_put_contents("/secrets/redis_export_key.priv", base64_encode(sodium_crypto_box_secretkey($keypair)));'
docker run -it -v $PWD/secrets:/secrets --user "$(id -u):$(id -g)" --rm php -r '$key = base64_encode(random_bytes(32)); file_put_contents("/secrets/db.key", $key);'

openssl req -newkey rsa:2048 -nodes -keyout secrets/harrie4.localdev.key -x509 -days 365 -out secrets/harrie4.localdev.crt  -subj '/CN=harrie-4/C=NL'
# This is not the best way maybe
docker run --rm --volume $PWD:/app debian:11 bash -c "apt-get update && apt-get install easy-rsa softhsm2 libsofthsm2 gnutls-bin libengine-pkcs11-openssl php --yes && cd /app && tools/./github_create_softhsm.sh && rm softhsm2.conf"
docker run --rm --volume $PWD:/app debian:11 bash -c "find /app/tokens -type d -exec chmod 777 {} \; && find /app/tokens -type f -exec chmod 666 {} \;"
docker run --rm --volume $PWD:/app debian:11 bash -c "chown -R $UID:nogroup /app/tokens"
find tokens -type d -exec chmod 700 {} \;
find tokens -type f -exec chmod 600 {} \;
echo $SOFTHSM2_CONF
{
	echo "directories.tokendir = $PWD/tokens/"
        echo "objectstore.backend = file"
        echo "log.level = ERROR"
        echo "slots.removable = false"
} > softhsm2.conf
