#!/bin/bash -e
PIN=0000
if [ ! -e certs ];
then
	mkdir certs
fi

if [ ! -e secrets ];
then
	mkdir secrets
fi

echo $PIN > certs/hsm.pin
echo $PIN > secrets/yubikey.pin
export GNUTLS_PIN=$PIN
export GNUTLS_SO_PIN=$PIN
PWD=$(pwd)
export SOFTHSM2_CONF=$PWD/softhsm2.conf

test -d tokens && rm -r tokens
mkdir tokens

{
	echo "directories.tokendir = $PWD/tokens/"
        echo "objectstore.backend = file"
        echo "log.level = ERROR"
        echo "slots.removable = false"
} > softhsm2.conf
echo $SOFTHSM2_CONF

softhsm2-util --init-token --free --label utimacoemulator --so-pin $PIN --pin $PIN
TOKEN=$(p11tool --list-token-urls | grep "token=utimacoemulator"| head -n 1)

p11tool --generate-rsa --bits 2048 --label changeme "$TOKEN" --login
openssl req -new -x509 -nodes -subj /CN=testCertificate -engine pkcs11 -keyform engine -key "$TOKEN;pin-value=$PIN" > ontvanger.pem
LABEL=$(openssl x509 -noout -serial -in ontvanger.pem | cut -d '=' -f2)
p11tool --set-label "$LABEL" --login "$TOKEN;object=changeme;type=public"
p11tool --set-label "$LABEL" --login "$TOKEN;object=changeme;type=private"

echo "Utimaco token: $TOKEN"
echo "Utimaco label: $LABEL"

softhsm2-util --init-token --free --label yubiemulator --so-pin $PIN --pin $PIN
TOKEN=$(p11tool --list-token-urls | grep yubiemulator | head -n 1)

p11tool --generate-rsa --bits 2048 --label "KEY MAN key" "$TOKEN" --login
openssl req -new -x509 -nodes -subj /CN=testCertificate -engine pkcs11 -keyform engine -key "$TOKEN;pin-value=$PIN" > yubi.pem
LABEL=$(openssl x509 -noout -serial -in yubi.pem | cut -d '=' -f2)

echo "Yubi token: $TOKEN"
echo "Yubi label: $LABEL"
