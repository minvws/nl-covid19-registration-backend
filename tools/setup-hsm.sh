#!/bin/bash
echo "This will destroy your current hsm setup!"
echo "DO NOT RUN THIS IN PRODUCTION AT ALL"
echo "Type yes to continue"
read var1
if
	test "$var1" = "yes to continue"
then
	echo smartass
	var1="yes"
fi
if
	test "$var1" != "yes"
then
	echo "Not continuing"
	exit
fi

if
	test -z "$PKCS_MODULE"
then
	echo "autolocating softhsm2.so pkcs module (yubikey emulator) (set PKCS_MODULE environment variable to override)"
	PKCS_MODULE="`locate -i softhsm2.so|head -n 1`"
	echo "PKCS_MODULE=$PKCS_MODULE"
fi

if
	echo "autolocating libcs_pkcs11_R2.so pkcs module (set UTIMACO_MODULE environment variable to override)"
	test -z "UTIMACO_MODULE"
then
	UTIMACO_MODULE="$(locate -i libcs_pkcs11_R2.so| grep $(uname -p | sed s/_/-/g) | grep "\/libcs" | head -1)"

	echo "UTIMACO_MODULE=$UTIMACO_MODULE"
fi

echo SoftHSM
echo emptying softhsm
serials=`softhsm2-util  --show-slots|grep Serial\ number | grep -Go "[0-9a-f]*$"`
for serial in $serials
do
	softhsm2-util --delete-token --serial $serial
done

echo init token slot on slot 0 with label "KEY MAN key"
softhsm2-util --init-token --slot 0 --pin 1234 --label "KEY MAN key" --so-pin 9876

echo pkcs11 generate keypair
pkcs11-tool  --module "$PKCS_MODULE" --login --pin 1234 --keypairgen --key-type rsa:4096 --label "KEY MAN key" --usage-sign

echo TODO Create openssl-pkcs11.cnf

echo create \'ontvanger42\' certificate
OPENSSL_CONF=./openssl-pkcs11.conf openssl req -new -x509 -subj /CN=Ontvanger42 -engine pkcs11 -keyform engine -key "pkcs11:token=KEY MAN key;object=KEY MAN key;pin-value=1234"  -out ontvanger42.pem -nodes -sha256

echo AES encrypt a test message
echo "test42424242" | openssl cms -encrypt -aes-128-cbc -outform pem ontvanger42.pem  > mail.msg

PKCS11_MODULE="$PKCS_MODULE" HSM_SLOT_LABEL='KEY MAN key' USERPIN=1234 python3 hsm.py mail.msg
